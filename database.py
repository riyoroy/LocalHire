"""
SQLite Database Layer for Local Hire.
Enforces foreign keys, unique constraints, and backend rules for blacklist & strike suspensions.
"""

import os
import sqlite3
import hashlib
import secrets
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from coordinates import ACCURACY_LEVELS, resolve_coordinates, validate_kerala_coordinates

DB_FILENAME = "localhire.db"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB_PATH = os.path.join(BASE_DIR, DB_FILENAME)
PROOFS_DIR = os.path.join(BASE_DIR, "assets", "proofs")


def get_connection(db_path: str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Creates a sqlite3 connection with Row factory and foreign keys enabled."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _hash_seed_password(password: str) -> Tuple[str, str]:
    """Generates salt and sha256 hash for seed accounts."""
    salt = secrets.token_hex(16)
    pwd_hash = hashlib.sha256((salt + password).encode("utf-8")).hexdigest()
    return pwd_hash, salt


class WorkerRating(tuple):
    """Container for worker rating metrics supporting tuple unpacking, attributes, and dict access."""

    def __new__(cls, avg_rating: Optional[float], review_count: int) -> "WorkerRating":
        return super().__new__(cls, (avg_rating, review_count))

    @property
    def avg_rating(self) -> Optional[float]:
        return self[0]

    @property
    def review_count(self) -> int:
        return self[1]

    def get(self, key: str, default: Any = None) -> Any:
        if key == "avg_rating":
            return self[0]
        if key == "review_count":
            return self[1]
        return default

    def __getitem__(self, item: Any) -> Any:
        if isinstance(item, str):
            if item == "avg_rating":
                return self[0]
            if item == "review_count":
                return self[1]
            raise KeyError(item)
        return tuple.__getitem__(self, item)


def init_db(db_path: str = DEFAULT_DB_PATH) -> None:
    """Initializes tables, directories, migrations, and seed data if database is fresh."""
    os.makedirs(PROOFS_DIR, exist_ok=True)
    conn = get_connection(db_path)
    cur = conn.cursor()

    # 1. Users table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        phone TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        salt TEXT NOT NULL,
        role TEXT CHECK(role IN ('worker', 'employer', 'admin')) NOT NULL,
        district TEXT NOT NULL,
        locality TEXT NOT NULL,
        latitude REAL,
        longitude REAL,
        location_accuracy TEXT DEFAULT 'approximate' CHECK(location_accuracy IN ('exact', 'address', 'approximate')),
        is_blacklisted INTEGER DEFAULT 0,  -- For employers
        is_suspended INTEGER DEFAULT 0,    -- For workers
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # 2. Jobs table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS jobs (
        job_id INTEGER PRIMARY KEY AUTOINCREMENT,
        employer_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        category TEXT NOT NULL,
        district TEXT NOT NULL,
        locality TEXT NOT NULL,
        latitude REAL,
        longitude REAL,
        location_accuracy TEXT DEFAULT 'approximate' CHECK(location_accuracy IN ('exact', 'address', 'approximate')),
        job_date TEXT NOT NULL,
        start_time TEXT NOT NULL,
        end_time TEXT NOT NULL,
        payment REAL NOT NULL,
        vacancies INTEGER NOT NULL DEFAULT 1 CHECK(vacancies >= 1),
        status TEXT DEFAULT 'open' CHECK(status IN ('open', 'closed', 'filled', 'completed', 'cancelled')),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (employer_id) REFERENCES users(user_id)
    );
    """)

    # 3. Applications table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS applications (
        application_id INTEGER PRIMARY KEY AUTOINCREMENT,
        job_id INTEGER NOT NULL,
        worker_id INTEGER NOT NULL,
        status TEXT DEFAULT 'pending' CHECK(status IN ('pending', 'accepted', 'rejected', 'completed')),
        payment_status TEXT DEFAULT 'unpaid' CHECK(payment_status IN ('unpaid', 'pending_confirmation', 'confirmed', 'disputed')),
        payment_proof_path TEXT,
        applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(job_id, worker_id),
        FOREIGN KEY (job_id) REFERENCES jobs(job_id),
        FOREIGN KEY (worker_id) REFERENCES users(user_id)
    );
    """)

    # 4. Complaints table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS complaints (
        complaint_id INTEGER PRIMARY KEY AUTOINCREMENT,
        complaint_type TEXT CHECK(complaint_type IN ('non_payment', 'no_show', 'unconfirmed_payment')) NOT NULL,
        job_id INTEGER NOT NULL,
        application_id INTEGER,
        complainant_id INTEGER NOT NULL,
        accused_id INTEGER NOT NULL,
        details TEXT NOT NULL,
        agreed_payment REAL,
        status TEXT DEFAULT 'submitted' CHECK(status IN ('submitted', 'under_review', 'verified', 'dismissed')),
        admin_notes TEXT,
        reviewed_by INTEGER,
        reviewed_at TIMESTAMP,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (job_id) REFERENCES jobs(job_id),
        FOREIGN KEY (application_id) REFERENCES applications(application_id),
        FOREIGN KEY (complainant_id) REFERENCES users(user_id),
        FOREIGN KEY (accused_id) REFERENCES users(user_id),
        FOREIGN KEY (reviewed_by) REFERENCES users(user_id)
    );
    """)

    # 5. Strikes table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS strikes (
        strike_id INTEGER PRIMARY KEY AUTOINCREMENT,
        worker_id INTEGER NOT NULL,
        complaint_id INTEGER NOT NULL,
        reason TEXT NOT NULL,
        is_active INTEGER DEFAULT 1,
        issued_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (worker_id) REFERENCES users(user_id),
        FOREIGN KEY (complaint_id) REFERENCES complaints(complaint_id)
    );
    """)

    # 6. Reviews table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS reviews (
        review_id INTEGER PRIMARY KEY AUTOINCREMENT,
        job_id INTEGER NOT NULL,
        employer_id INTEGER NOT NULL,
        worker_id INTEGER NOT NULL,
        rating INTEGER CHECK(rating BETWEEN 1 AND 5) NOT NULL,
        comment TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(job_id, worker_id),
        FOREIGN KEY (job_id) REFERENCES jobs(job_id),
        FOREIGN KEY (employer_id) REFERENCES users(user_id),
        FOREIGN KEY (worker_id) REFERENCES users(user_id)
    );
    """)

    conn.commit()

    # Idempotent schema migration for existing databases
    for table_name in ("users", "jobs"):
        cur.execute(f"PRAGMA table_info({table_name})")
        existing_cols = {row["name"] for row in cur.fetchall()}
        if "latitude" not in existing_cols:
            cur.execute(f"ALTER TABLE {table_name} ADD COLUMN latitude REAL")
        if "longitude" not in existing_cols:
            cur.execute(f"ALTER TABLE {table_name} ADD COLUMN longitude REAL")
        if "location_accuracy" not in existing_cols:
            cur.execute(f"ALTER TABLE {table_name} ADD COLUMN location_accuracy TEXT DEFAULT 'approximate'")
        if table_name == "jobs" and "vacancies" not in existing_cols:
            cur.execute("ALTER TABLE jobs ADD COLUMN vacancies INTEGER NOT NULL DEFAULT 1")

    cur.execute("PRAGMA table_info(applications)")
    app_cols = {row["name"] for row in cur.fetchall()}
    if "payment_status" not in app_cols:
        cur.execute("ALTER TABLE applications ADD COLUMN payment_status TEXT DEFAULT 'unpaid'")
    if "payment_proof_path" not in app_cols:
        cur.execute("ALTER TABLE applications ADD COLUMN payment_proof_path TEXT")

    cur.execute("PRAGMA table_info(complaints)")
    comp_cols = {row["name"] for row in cur.fetchall()}
    if "application_id" not in comp_cols:
        cur.execute("ALTER TABLE complaints ADD COLUMN application_id INTEGER")
    conn.commit()

    # Backfill missing coordinates, location_accuracy, vacancies, and payment_status
    cur.execute("UPDATE applications SET payment_status = 'unpaid' WHERE payment_status IS NULL OR payment_status = ''")
    cur.execute("UPDATE jobs SET vacancies = 1 WHERE vacancies IS NULL OR vacancies < 1")
    for table_name, id_col in (("users", "user_id"), ("jobs", "job_id")):
        cur.execute(f"UPDATE {table_name} SET location_accuracy = 'approximate' WHERE location_accuracy IS NULL OR location_accuracy = ''")
        cur.execute(f"SELECT {id_col}, locality FROM {table_name} WHERE latitude IS NULL OR longitude IS NULL")
        for row in cur.fetchall():
            coords = resolve_coordinates(row["locality"])
            if coords:
                cur.execute(
                    f"UPDATE {table_name} SET latitude = ?, longitude = ? WHERE {id_col} = ?",
                    (coords[0], coords[1], row[id_col]),
                )
    conn.commit()

    # Ensure jobs.status CHECK constraint allows 'closed' and vacancies >= 1 on existing databases
    cur.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='jobs'")
    jobs_ddl_row = cur.fetchone()
    jobs_sql = (jobs_ddl_row["sql"] or "") if jobs_ddl_row else ""
    if jobs_ddl_row and ("'closed'" not in jobs_sql or "vacancies" not in jobs_sql):
        conn.execute("PRAGMA foreign_keys = OFF;")
        cur.execute("BEGIN")
        cur.execute("""
        CREATE TABLE jobs_migrated (
            job_id INTEGER PRIMARY KEY AUTOINCREMENT,
            employer_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            district TEXT NOT NULL,
            locality TEXT NOT NULL,
            latitude REAL,
            longitude REAL,
            location_accuracy TEXT DEFAULT 'approximate' CHECK(location_accuracy IN ('exact', 'address', 'approximate')),
            job_date TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            payment REAL NOT NULL,
            vacancies INTEGER NOT NULL DEFAULT 1 CHECK(vacancies >= 1),
            status TEXT DEFAULT 'open' CHECK(status IN ('open', 'closed', 'filled', 'completed', 'cancelled')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (employer_id) REFERENCES users(user_id)
        )
        """)
        cur.execute("""
        INSERT INTO jobs_migrated (
            job_id, employer_id, title, category, district, locality,
            latitude, longitude, location_accuracy,
            job_date, start_time, end_time, payment, vacancies, status, created_at
        )
        SELECT
            job_id, employer_id, title, category, district, locality,
            latitude, longitude, COALESCE(location_accuracy, 'approximate'),
            job_date, start_time, end_time, payment, COALESCE(vacancies, 1), status, created_at
        FROM jobs
        """)
        cur.execute("DROP TABLE jobs")
        cur.execute("ALTER TABLE jobs_migrated RENAME TO jobs")
        conn.commit()
        conn.execute("PRAGMA foreign_keys = ON;")

    # Ensure complaints.complaint_type CHECK constraint allows 'unconfirmed_payment' on existing databases
    cur.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='complaints'")
    comp_ddl_row = cur.fetchone()
    comp_sql = (comp_ddl_row["sql"] or "") if comp_ddl_row else ""
    if comp_ddl_row and "'unconfirmed_payment'" not in comp_sql:
        conn.execute("PRAGMA foreign_keys = OFF;")
        cur.execute("BEGIN")
        cur.execute("""
        CREATE TABLE complaints_migrated (
            complaint_id INTEGER PRIMARY KEY AUTOINCREMENT,
            complaint_type TEXT CHECK(complaint_type IN ('non_payment', 'no_show', 'unconfirmed_payment')) NOT NULL,
            job_id INTEGER NOT NULL,
            application_id INTEGER,
            complainant_id INTEGER NOT NULL,
            accused_id INTEGER NOT NULL,
            details TEXT NOT NULL,
            agreed_payment REAL,
            status TEXT DEFAULT 'submitted' CHECK(status IN ('submitted', 'under_review', 'verified', 'dismissed')),
            admin_notes TEXT,
            reviewed_by INTEGER,
            reviewed_at TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (job_id) REFERENCES jobs(job_id),
            FOREIGN KEY (application_id) REFERENCES applications(application_id),
            FOREIGN KEY (complainant_id) REFERENCES users(user_id),
            FOREIGN KEY (accused_id) REFERENCES users(user_id),
            FOREIGN KEY (reviewed_by) REFERENCES users(user_id)
        )
        """)
        cur.execute("""
        INSERT INTO complaints_migrated (
            complaint_id, complaint_type, job_id, application_id, complainant_id, accused_id,
            details, agreed_payment, status, admin_notes, reviewed_by, reviewed_at, created_at
        )
        SELECT
            complaint_id, complaint_type, job_id, application_id, complainant_id, accused_id,
            details, agreed_payment, status, admin_notes, reviewed_by, reviewed_at, created_at
        FROM complaints
        """)
        cur.execute("DROP TABLE complaints")
        cur.execute("ALTER TABLE complaints_migrated RENAME TO complaints")
        conn.commit()
        conn.execute("PRAGMA foreign_keys = ON;")

    # Seed data if jobs count is 0
    cur.execute("SELECT COUNT(*) as count FROM jobs")
    job_count = cur.fetchone()["count"]

    if job_count == 0:
        # Seed Admin user
        admin_hash, admin_salt = _hash_seed_password("admin123")
        admin_coords = resolve_coordinates("Kaloor, Ernakulam") or (9.9934, 76.2970)
        cur.execute("""
        INSERT OR IGNORE INTO users (name, phone, password_hash, salt, role, district, locality, latitude, longitude)
        VALUES (?, ?, ?, ?, 'admin', 'Ernakulam', 'Kaloor, Ernakulam', ?, ?)
        """, ("System Administrator", "0000000000", admin_hash, admin_salt, admin_coords[0], admin_coords[1]))

        # Seed Employer user
        emp_hash, emp_salt = _hash_seed_password("pass123")
        emp_coords = resolve_coordinates("Chinnakada, Kollam") or (8.8856, 76.5864)
        cur.execute("""
        INSERT OR IGNORE INTO users (name, phone, password_hash, salt, role, district, locality, latitude, longitude)
        VALUES (?, ?, ?, ?, 'employer', 'Kollam', 'Chinnakada, Kollam', ?, ?)
        """, ("Anand Retailers", "9876543210", emp_hash, emp_salt, emp_coords[0], emp_coords[1]))

        # Seed Worker user
        wkr_hash, wkr_salt = _hash_seed_password("pass123")
        wkr_coords = resolve_coordinates("Kundara, Kollam") or (8.9602, 76.6822)
        cur.execute("""
        INSERT OR IGNORE INTO users (name, phone, password_hash, salt, role, district, locality, latitude, longitude)
        VALUES (?, ?, ?, ?, 'worker', 'Kollam', 'Kundara, Kollam', ?, ?)
        """, ("Rahul K", "9123456789", wkr_hash, wkr_salt, wkr_coords[0], wkr_coords[1]))

        conn.commit()

        # Retrieve employer id
        cur.execute("SELECT user_id FROM users WHERE phone = '9876543210'")
        emp_row = cur.fetchone()
        if emp_row:
            employer_id = emp_row["user_id"]

            sample_jobs = [
                (
                    employer_id,
                    "Sales Assistant",
                    "Retail",
                    "Kollam",
                    "Chinnakada, Kollam",
                    *(resolve_coordinates("Chinnakada, Kollam") or (8.8856, 76.5864)),
                    "2026-11-15",
                    "09:00",
                    "18:00",
                    600.0,
                    "open",
                ),
                (
                    employer_id,
                    "Wedding Catering Server",
                    "Hospitality",
                    "Ernakulam",
                    "Kaloor, Ernakulam",
                    *(resolve_coordinates("Kaloor, Ernakulam") or (9.9934, 76.2970)),
                    "2026-11-16",
                    "17:00",
                    "23:00",
                    500.0,
                    "open",
                ),
                (
                    employer_id,
                    "Inventory Helper",
                    "Logistics",
                    "Thiruvananthapuram",
                    "Palayam, Thiruvananthapuram",
                    *(resolve_coordinates("Palayam, Thiruvananthapuram") or (8.5029, 76.9537)),
                    "2026-11-17",
                    "08:00",
                    "14:00",
                    400.0,
                    "open",
                ),
                (
                    employer_id,
                    "Customer Calling Assistant",
                    "Telemarketing",
                    "Ernakulam",
                    "Edappally, Ernakulam",
                    *(resolve_coordinates("Edappally, Ernakulam") or (10.0236, 76.3116)),
                    "2026-11-18",
                    "10:00",
                    "15:00",
                    350.0,
                    "open",
                ),
            ]

            cur.executemany("""
            INSERT INTO jobs (employer_id, title, category, district, locality, latitude, longitude, job_date, start_time, end_time, payment, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, sample_jobs)
            conn.commit()

    conn.close()


# ==============================================================================
# USER OPERATIONS
# ==============================================================================

def get_user_by_phone(phone: str, db_path: str = DEFAULT_DB_PATH) -> Optional[Dict[str, Any]]:
    """Fetches user record by phone number."""
    conn = get_connection(db_path)
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE phone = ?", (phone.strip(),))
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None


def get_user_by_id(user_id: int, db_path: str = DEFAULT_DB_PATH) -> Optional[Dict[str, Any]]:
    """Fetches user record by user_id."""
    conn = get_connection(db_path)
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None


def _validate_coordinates(latitude: Optional[float], longitude: Optional[float]) -> Tuple[Optional[float], Optional[float]]:
    """Validates optional latitude/longitude pair against Kerala bounds."""
    if latitude is None and longitude is None:
        return None, None
    return validate_kerala_coordinates(latitude, longitude)


def _validate_accuracy(location_accuracy: Optional[str]) -> str:
    """Validates and normalizes location_accuracy."""
    val = (location_accuracy or "approximate").strip().lower()
    if val not in ACCURACY_LEVELS:
        raise ValueError(f"Invalid location accuracy '{location_accuracy}'. Must be one of {ACCURACY_LEVELS}.")
    return val


def create_user(
    name: str,
    phone: str,
    password_hash: str,
    salt: str,
    role: str,
    district: str,
    locality: str,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    location_accuracy: str = "approximate",
    db_path: str = DEFAULT_DB_PATH,
) -> int:
    """Registers a new user. Raises ValueError on duplicate phone or validation error."""
    phone = phone.strip()
    if not (phone.isdigit() and len(phone) == 10):
        raise ValueError("Phone number must be exactly 10 digits.")

    if role not in ("worker", "employer", "admin"):
        raise ValueError("Invalid user role specified.")

    acc_val = _validate_accuracy(location_accuracy)
    lat_val, lon_val = _validate_coordinates(latitude, longitude)
    if lat_val is None or lon_val is None:
        coords = resolve_coordinates(locality)
        if coords:
            lat_val, lon_val = coords
            acc_val = "approximate"

    conn = get_connection(db_path)
    cur = conn.cursor()
    try:
        cur.execute("""
        INSERT INTO users (name, phone, password_hash, salt, role, district, locality, latitude, longitude, location_accuracy)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (name.strip(), phone, password_hash, salt, role, district.strip(), locality.strip(), lat_val, lon_val, acc_val))
        conn.commit()
        user_id = cur.lastrowid
        return user_id
    except sqlite3.IntegrityError as e:
        if "UNIQUE constraint failed: users.phone" in str(e):
            raise ValueError(f"Phone number '{phone}' is already registered.")
        raise ValueError(f"Registration error: {e}")
    finally:
        conn.close()


def update_user_location(
    user_id: int,
    district: str,
    locality: str,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    location_accuracy: str = "exact",
    db_path: str = DEFAULT_DB_PATH,
) -> bool:
    """Updates a user's saved district, locality label, precise coordinates, and accuracy level."""
    if not district.strip() or not locality.strip():
        raise ValueError("District and locality cannot be empty.")

    acc_val = _validate_accuracy(location_accuracy)
    lat_val, lon_val = _validate_coordinates(latitude, longitude)
    if lat_val is None or lon_val is None:
        coords = resolve_coordinates(locality)
        if not coords:
            raise ValueError("Please provide valid coordinates or select a known Kerala locality.")
        lat_val, lon_val = coords
        acc_val = "approximate"

    conn = get_connection(db_path)
    cur = conn.cursor()
    try:
        cur.execute("""
        UPDATE users
        SET district = ?, locality = ?, latitude = ?, longitude = ?, location_accuracy = ?
        WHERE user_id = ?
        """, (district.strip(), locality.strip(), lat_val, lon_val, acc_val, user_id))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


def get_all_users(role: Optional[str] = None, db_path: str = DEFAULT_DB_PATH) -> List[Dict[str, Any]]:
    """Fetches all users, optionally filtered by role."""
    conn = get_connection(db_path)
    cur = conn.cursor()
    if role:
        cur.execute("SELECT * FROM users WHERE role = ? ORDER BY user_id DESC", (role,))
    else:
        cur.execute("SELECT * FROM users ORDER BY user_id DESC")
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ==============================================================================
# JOB OPERATIONS
# ==============================================================================

def create_job(
    employer_id: int,
    title: str,
    category: str,
    district: str,
    locality: str,
    job_date: str,
    start_time: str,
    end_time: str,
    payment: float,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    location_accuracy: str = "approximate",
    vacancies: int = 1,
    db_path: str = DEFAULT_DB_PATH,
) -> int:
    """
    Creates a new job posting.
    STRICT BACKEND ENFORCEMENT: Rejects job creation if employer is blacklisted.
    """
    conn = get_connection(db_path)
    cur = conn.cursor()

    # Verify employer account and blacklist status
    cur.execute("SELECT role, is_blacklisted FROM users WHERE user_id = ?", (employer_id,))
    emp = cur.fetchone()
    if not emp:
        conn.close()
        raise ValueError("Employer account not found.")

    if emp["role"] != "employer":
        conn.close()
        raise ValueError("Only registered employers can post jobs.")

    if emp["is_blacklisted"] == 1:
        conn.close()
        raise ValueError(
            "Account is blacklisted due to verified wage theft or non-payment disputes. Job posting is forbidden."
        )

    if payment <= 0:
        conn.close()
        raise ValueError("Payment amount must be greater than zero.")

    try:
        vac_int = int(vacancies)
        if vac_int < 1:
            raise ValueError()
    except (TypeError, ValueError):
        conn.close()
        raise ValueError("Number of workers needed (vacancies) must be at least 1.")

    try:
        acc_val = _validate_accuracy(location_accuracy)
        lat_val, lon_val = _validate_coordinates(latitude, longitude)
    except ValueError:
        conn.close()
        raise

    if lat_val is None or lon_val is None:
        coords = resolve_coordinates(locality)
        if coords:
            lat_val, lon_val = coords
            acc_val = "approximate"

    cur.execute("""
    INSERT INTO jobs (employer_id, title, category, district, locality, latitude, longitude, location_accuracy, job_date, start_time, end_time, payment, vacancies, status)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'open')
    """, (
        employer_id,
        title.strip(),
        category.strip(),
        district.strip(),
        locality.strip(),
        lat_val,
        lon_val,
        acc_val,
        job_date.strip(),
        start_time.strip(),
        end_time.strip(),
        float(payment),
        vac_int,
    ))
    conn.commit()
    job_id = cur.lastrowid
    conn.close()
    return job_id


def get_jobs(
    status: Optional[str] = "open",
    category: Optional[str] = None,
    db_path: str = DEFAULT_DB_PATH,
) -> List[Dict[str, Any]]:
    """Fetches jobs joined with employer profile details."""
    conn = get_connection(db_path)
    cur = conn.cursor()

    query = """
    SELECT j.*,
           u.name as employer_name, u.phone as employer_phone, u.locality as employer_locality,
           (SELECT COUNT(*) FROM applications a WHERE a.job_id = j.job_id AND a.status IN ('accepted', 'completed')) as accepted_count
    FROM jobs j
    JOIN users u ON j.employer_id = u.user_id
    WHERE 1=1
    """
    params: List[Any] = []

    if status and status != "all":
        query += " AND j.status = ?"
        params.append(status)

    if category and category != "All Categories":
        query += " AND j.category = ?"
        params.append(category)

    query += " ORDER BY j.job_id DESC"

    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_jobs_by_employer(employer_id: int, db_path: str = DEFAULT_DB_PATH) -> List[Dict[str, Any]]:
    """Fetches all jobs posted by a specific employer with applicant counts."""
    conn = get_connection(db_path)
    cur = conn.cursor()
    cur.execute("""
    SELECT j.*,
           COUNT(a.application_id) as applicant_count,
           SUM(CASE WHEN a.status = 'pending' THEN 1 ELSE 0 END) as pending_applicant_count,
           SUM(CASE WHEN a.status IN ('accepted', 'completed') THEN 1 ELSE 0 END) as accepted_applicant_count
    FROM jobs j
    LEFT JOIN applications a ON j.job_id = a.job_id
    WHERE j.employer_id = ?
    GROUP BY j.job_id
    ORDER BY j.job_id DESC
    """, (employer_id,))
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_job_by_id(job_id: int, db_path: str = DEFAULT_DB_PATH) -> Optional[Dict[str, Any]]:
    """Fetches a specific job by ID with employer info."""
    conn = get_connection(db_path)
    cur = conn.cursor()
    cur.execute("""
    SELECT j.*, u.name as employer_name, u.phone as employer_phone, u.locality as employer_locality
    FROM jobs j
    JOIN users u ON j.employer_id = u.user_id
    WHERE j.job_id = ?
    """, (job_id,))
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None


def update_job_status(job_id: int, new_status: str, employer_id: Optional[int] = None, db_path: str = DEFAULT_DB_PATH) -> bool:
    """Updates job status (open, closed, filled, completed, cancelled)."""
    if new_status not in ("open", "closed", "filled", "completed", "cancelled"):
        raise ValueError("Invalid job status.")

    conn = get_connection(db_path)
    cur = conn.cursor()

    if employer_id is not None:
        cur.execute("SELECT employer_id FROM jobs WHERE job_id = ?", (job_id,))
        job = cur.fetchone()
        if not job or job["employer_id"] != employer_id:
            conn.close()
            raise ValueError("Unauthorized to update this job.")

    cur.execute("UPDATE jobs SET status = ? WHERE job_id = ?", (new_status, job_id))
    conn.commit()
    updated = cur.rowcount > 0
    conn.close()
    return updated


# ==============================================================================
# APPLICATION OPERATIONS
# ==============================================================================

def apply_for_job(job_id: int, worker_id: int, db_path: str = DEFAULT_DB_PATH) -> int:
    """
    Worker applies for a job.
    STRICT BACKEND ENFORCEMENT: Rejects application if worker is suspended.
    """
    conn = get_connection(db_path)
    cur = conn.cursor()

    # Verify worker role and suspension status
    cur.execute("SELECT role, is_suspended FROM users WHERE user_id = ?", (worker_id,))
    worker = cur.fetchone()
    if not worker:
        conn.close()
        raise ValueError("Worker account not found.")

    if worker["role"] != "worker":
        conn.close()
        raise ValueError("Only registered workers can apply for jobs.")

    if worker["is_suspended"] == 1:
        conn.close()
        raise ValueError(
            "Account is suspended due to active strikes. You cannot apply for jobs."
        )

    # Check job status
    cur.execute("SELECT status FROM jobs WHERE job_id = ?", (job_id,))
    job = cur.fetchone()
    if not job:
        conn.close()
        raise ValueError("Job not found.")

    if job["status"] != "open":
        conn.close()
        raise ValueError("This job is no longer accepting applications.")

    # Check existing application
    cur.execute("SELECT application_id, status FROM applications WHERE job_id = ? AND worker_id = ?", (job_id, worker_id))
    existing = cur.fetchone()
    if existing:
        conn.close()
        raise ValueError(f"You have already applied for this job (Status: {existing['status']}).")

    try:
        cur.execute("""
        INSERT INTO applications (job_id, worker_id, status)
        VALUES (?, ?, 'pending')
        """, (job_id, worker_id))
        conn.commit()
        app_id = cur.lastrowid
        conn.close()
        return app_id
    except sqlite3.IntegrityError as e:
        conn.close()
        raise ValueError(f"Application error: {e}")


def get_worker_applications(worker_id: int, db_path: str = DEFAULT_DB_PATH) -> List[Dict[str, Any]]:
    """Fetches all applications submitted by a worker with job and employer details."""
    conn = get_connection(db_path)
    cur = conn.cursor()
    cur.execute("""
    SELECT a.*,
           j.title as job_title, j.category as job_category, j.district as job_district,
           j.locality as job_locality, j.latitude as job_latitude, j.longitude as job_longitude,
           j.location_accuracy as job_location_accuracy,
           j.job_date, j.start_time, j.end_time, j.payment,
           j.status as job_status, j.employer_id,
           u.name as employer_name, u.phone as employer_phone
    FROM applications a
    JOIN jobs j ON a.job_id = j.job_id
    JOIN users u ON j.employer_id = u.user_id
    WHERE a.worker_id = ?
    ORDER BY a.application_id DESC
    """, (worker_id,))
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_job_applicants(job_id: int, db_path: str = DEFAULT_DB_PATH) -> List[Dict[str, Any]]:
    """Fetches all applicants for a given job with worker profile, active strikes, and ratings."""
    conn = get_connection(db_path)
    cur = conn.cursor()
    cur.execute("""
    SELECT a.*,
           u.name as worker_name, u.phone as worker_phone, u.district as worker_district,
           u.locality as worker_locality,
           ROUND(u.latitude, 2) as worker_latitude, ROUND(u.longitude, 2) as worker_longitude,
           u.location_accuracy as worker_location_accuracy,
           u.is_suspended as worker_is_suspended,
           (SELECT COUNT(*) FROM strikes s WHERE s.worker_id = u.user_id AND s.is_active = 1) as active_strikes_count,
           (SELECT ROUND(AVG(r.rating), 1) FROM reviews r WHERE r.worker_id = u.user_id) as avg_rating,
           (SELECT COUNT(*) FROM reviews r WHERE r.worker_id = u.user_id) as review_count
    FROM applications a
    JOIN users u ON a.worker_id = u.user_id
    WHERE a.job_id = ?
    ORDER BY a.application_id DESC
    """, (job_id,))
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def update_application_status(
    application_id: int,
    new_status: str,
    employer_id: Optional[int] = None,
    db_path: str = DEFAULT_DB_PATH,
) -> bool:
    """
    Updates applicant status ('accepted', 'rejected', 'completed').
    When an employer accepts a pending applicant:
      - Verifies job ownership, pending application status, and open job status.
      - Prevents accepting a second applicant for the same shift.
      - Atomically sets application status to 'accepted' AND job status to 'closed'
        within the same database transaction.
    Rejecting an applicant leaves the job status unchanged.
    """
    if new_status not in ("pending", "accepted", "rejected", "completed"):
        raise ValueError("Invalid application status.")

    conn = get_connection(db_path)
    cur = conn.cursor()

    try:
        cur.execute("BEGIN")
        cur.execute("""
        SELECT a.job_id, a.status as app_status, j.employer_id, j.status as job_status, COALESCE(j.vacancies, 1) as vacancies
        FROM applications a
        JOIN jobs j ON a.job_id = j.job_id
        WHERE a.application_id = ?
        """, (application_id,))
        row = cur.fetchone()
        if not row:
            raise ValueError("Application not found.")

        if employer_id is not None and row["employer_id"] != employer_id:
            raise ValueError("Unauthorized to update this application.")

        current_app_status = row["app_status"]

        if current_app_status == new_status:
            raise ValueError(f"Application is already '{new_status}'.")

        if new_status in ("accepted", "rejected") and current_app_status != "pending":
            raise ValueError(
                f"Cannot change application status from '{current_app_status}' to '{new_status}'."
            )

        if new_status == "accepted":
            if row["job_status"] != "open":
                raise ValueError("Cannot accept applicant because this job listing is already closed.")

            vacancies = int(row["vacancies"] or 1)
            cur.execute(
                "SELECT COUNT(*) as cnt FROM applications WHERE job_id = ? AND status IN ('accepted', 'completed')",
                (row["job_id"],),
            )
            current_accepted = int(cur.fetchone()["cnt"])
            if current_accepted >= vacancies:
                raise ValueError("All available spots for this shift have already been filled.")

            cur.execute("UPDATE applications SET status = 'accepted' WHERE application_id = ?", (application_id,))
            if (current_accepted + 1) >= vacancies:
                cur.execute("UPDATE jobs SET status = 'closed' WHERE job_id = ?", (row["job_id"],))
        else:
            cur.execute("UPDATE applications SET status = ? WHERE application_id = ?", (new_status, application_id))

        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def withdraw_application(application_id: int, worker_id: int, db_path: str = DEFAULT_DB_PATH) -> bool:
    """Allows a worker to withdraw their own 'pending' application before acceptance."""
    conn = get_connection(db_path)
    cur = conn.cursor()
    try:
        cur.execute(
            "SELECT worker_id, status FROM applications WHERE application_id = ?",
            (application_id,),
        )
        row = cur.fetchone()
        if not row:
            raise ValueError("Application not found.")
        if row["worker_id"] != worker_id:
            raise ValueError("Unauthorized to withdraw this application.")
        if row["status"] != "pending":
            raise ValueError(f"Cannot withdraw application with status '{row['status']}'.")

        cur.execute("DELETE FROM applications WHERE application_id = ?", (application_id,))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


def complete_shift(job_id: int, employer_id: int, db_path: str = DEFAULT_DB_PATH) -> int:
    """
    Marks a shift as 'completed' and transitions all 'accepted' applications on it to 'completed',
    unlocking employer reviews.
    """
    conn = get_connection(db_path)
    cur = conn.cursor()
    try:
        cur.execute("BEGIN")
        cur.execute("SELECT employer_id, status FROM jobs WHERE job_id = ?", (job_id,))
        job = cur.fetchone()
        if not job:
            raise ValueError("Job listing not found.")
        if job["employer_id"] != employer_id:
            raise ValueError("Unauthorized to complete this shift.")
        if job["status"] == "cancelled":
            raise ValueError("Cannot complete a cancelled shift.")

        cur.execute(
            "SELECT COUNT(*) as cnt FROM applications WHERE job_id = ? AND status IN ('accepted', 'completed')",
            (job_id,),
        )
        if cur.fetchone()["cnt"] == 0:
            raise ValueError("At least one accepted worker is required before marking a shift completed.")

        cur.execute("UPDATE jobs SET status = 'completed' WHERE job_id = ?", (job_id,))
        cur.execute(
            "UPDATE applications SET status = 'completed' WHERE job_id = ? AND status = 'accepted'",
            (job_id,),
        )
        updated_apps = cur.rowcount
        conn.commit()
        return updated_apps
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def mark_application_paid_and_completed(
    application_id: int,
    employer_id: int,
    proof_relative_path: str,
    db_path: str = DEFAULT_DB_PATH,
) -> bool:
    """
    Settles an individual worker application: saves the uploaded payment proof path,
    marks applications.status = 'completed', and sets payment_status = 'pending_confirmation'.
    """
    if not proof_relative_path or not proof_relative_path.strip():
        raise ValueError("A payment screenshot proof is required before completing payout.")

    conn = get_connection(db_path)
    cur = conn.cursor()
    try:
        cur.execute("BEGIN")
        cur.execute("""
        SELECT a.status as app_status, j.employer_id
        FROM applications a
        JOIN jobs j ON a.job_id = j.job_id
        WHERE a.application_id = ?
        """, (application_id,))
        row = cur.fetchone()
        if not row:
            raise ValueError("Application not found.")
        if row["employer_id"] != employer_id:
            raise ValueError("Unauthorized to settle this application.")
        if row["app_status"] not in ("accepted", "completed"):
            raise ValueError("Only accepted or completed applications can be marked paid.")

        cur.execute("""
        UPDATE applications
        SET status = 'completed',
            payment_status = 'pending_confirmation',
            payment_proof_path = ?
        WHERE application_id = ?
        """, (proof_relative_path.strip(), application_id))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def confirm_payment_received(
    application_id: int,
    worker_id: int,
    db_path: str = DEFAULT_DB_PATH,
) -> bool:
    """Worker confirms receipt of payment after reviewing the employer's screenshot proof."""
    conn = get_connection(db_path)
    cur = conn.cursor()
    try:
        cur.execute(
            "SELECT worker_id, payment_status FROM applications WHERE application_id = ?",
            (application_id,),
        )
        row = cur.fetchone()
        if not row:
            raise ValueError("Application not found.")
        if row["worker_id"] != worker_id:
            raise ValueError("Unauthorized to confirm payment for this application.")
        if row["payment_status"] != "pending_confirmation":
            raise ValueError("Payment is not currently awaiting confirmation.")

        cur.execute(
            "UPDATE applications SET payment_status = 'confirmed' WHERE application_id = ?",
            (application_id,),
        )
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


# ==============================================================================
# COMPLAINTS & DISPUTE OPERATIONS
# ==============================================================================

def file_complaint(
    complaint_type: str,
    job_id: int,
    complainant_id: int,
    accused_id: int,
    details: str,
    agreed_payment: Optional[float] = None,
    application_id: Optional[int] = None,
    db_path: str = DEFAULT_DB_PATH,
) -> int:
    """
    Submits a dispute complaint linked to the relevant application_id:
    - 'non_payment': Worker reports employer non-payment/fake proof on accepted/completed shift.
    - 'unconfirmed_payment': Employer escalates when worker withholds confirmation of valid payout.
    - 'no_show': Employer reports worker no-show on accepted/completed shift.
    """
    if complaint_type not in ("non_payment", "no_show", "unconfirmed_payment"):
        raise ValueError("Complaint type must be 'non_payment', 'no_show', or 'unconfirmed_payment'.")

    if not details.strip():
        raise ValueError("Complaint details cannot be blank.")

    conn = get_connection(db_path)
    cur = conn.cursor()

    try:
        cur.execute("BEGIN")
        resolved_app_id = application_id

        # 1. Non-Payment dispute verification (Worker -> Employer)
        if complaint_type == "non_payment":
            cur.execute("SELECT role FROM users WHERE user_id = ?", (complainant_id,))
            comp = cur.fetchone()
            if not comp or comp["role"] != "worker":
                raise ValueError("Only workers can lodge non-payment complaints.")

            cur.execute("""
            SELECT a.application_id, a.status, j.payment, j.employer_id
            FROM applications a
            JOIN jobs j ON a.job_id = j.job_id
            WHERE a.job_id = ? AND a.worker_id = ?
            """, (job_id, complainant_id))
            app_row = cur.fetchone()
            if not app_row:
                raise ValueError("No record found of you working on this job.")

            if app_row["status"] not in ("accepted", "completed"):
                raise ValueError("Non-payment disputes can only be lodged for jobs marked 'accepted' or 'completed'.")

            resolved_app_id = app_row["application_id"]
            accused_id = app_row["employer_id"]
            if agreed_payment is None or agreed_payment <= 0:
                agreed_payment = app_row["payment"]

            cur.execute(
                "UPDATE applications SET payment_status = 'disputed' WHERE application_id = ?",
                (resolved_app_id,),
            )

        # 2. Unconfirmed Payment dispute verification (Employer -> Worker)
        elif complaint_type == "unconfirmed_payment":
            cur.execute("SELECT role FROM users WHERE user_id = ?", (complainant_id,))
            comp = cur.fetchone()
            if not comp or comp["role"] != "employer":
                raise ValueError("Only employers can report unconfirmed payment receipts.")

            cur.execute("""
            SELECT a.application_id, a.status, a.payment_status, j.employer_id, j.payment
            FROM applications a
            JOIN jobs j ON a.job_id = j.job_id
            WHERE a.job_id = ? AND a.worker_id = ?
            """, (job_id, accused_id))
            app_row = cur.fetchone()
            if not app_row or app_row["employer_id"] != complainant_id:
                raise ValueError("This job does not belong to you or worker did not apply.")

            if app_row["payment_status"] != "pending_confirmation":
                raise ValueError("Unconfirmed receipt disputes apply only when payment is pending confirmation.")

            resolved_app_id = app_row["application_id"]
            if agreed_payment is None:
                agreed_payment = app_row["payment"]

            cur.execute(
                "UPDATE applications SET payment_status = 'disputed' WHERE application_id = ?",
                (resolved_app_id,),
            )

        # 3. No-Show dispute verification (Employer -> Worker)
        elif complaint_type == "no_show":
            cur.execute("SELECT role FROM users WHERE user_id = ?", (complainant_id,))
            comp = cur.fetchone()
            if not comp or comp["role"] != "employer":
                raise ValueError("Only employers can report worker no-shows.")

            cur.execute("""
            SELECT a.application_id, a.status, j.employer_id, j.payment
            FROM applications a
            JOIN jobs j ON a.job_id = j.job_id
            WHERE a.job_id = ? AND a.worker_id = ?
            """, (job_id, accused_id))
            app_row = cur.fetchone()
            if not app_row or app_row["employer_id"] != complainant_id:
                raise ValueError("This job does not belong to you or worker did not apply.")

            if app_row["status"] not in ("accepted", "completed"):
                raise ValueError("No-show disputes can only be filed against accepted or completed workers.")

            resolved_app_id = app_row["application_id"]
            if agreed_payment is None:
                agreed_payment = app_row["payment"]

        cur.execute("""
        INSERT INTO complaints (complaint_type, job_id, application_id, complainant_id, accused_id, details, agreed_payment, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'submitted')
        """, (complaint_type, job_id, resolved_app_id, complainant_id, accused_id, details.strip(), agreed_payment))
        conn.commit()
        return cur.lastrowid
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_all_complaints(
    complaint_type: Optional[str] = None,
    status: Optional[str] = None,
    db_path: str = DEFAULT_DB_PATH,
) -> List[Dict[str, Any]]:
    """Fetches all complaints with complainant, accused, job, and application payment evidence details."""
    conn = get_connection(db_path)
    cur = conn.cursor()

    query = """
    SELECT c.*,
           j.title as job_title, j.category as job_category, j.district as job_district,
           j.locality as job_locality, j.job_date, j.payment as job_payment, j.employer_id as job_employer_id,
           u1.name as complainant_name, u1.phone as complainant_phone, u1.role as complainant_role,
           u2.name as accused_name, u2.phone as accused_phone, u2.role as accused_role,
           u2.is_blacklisted as accused_is_blacklisted, u2.is_suspended as accused_is_suspended,
           a.application_id as linked_application_id,
           a.status as application_status,
           a.payment_status as payment_status,
           a.payment_proof_path as payment_proof_path
    FROM complaints c
    JOIN jobs j ON c.job_id = j.job_id
    JOIN users u1 ON c.complainant_id = u1.user_id
    JOIN users u2 ON c.accused_id = u2.user_id
    LEFT JOIN applications a ON a.application_id = COALESCE(
        c.application_id,
        (SELECT a2.application_id FROM applications a2
         WHERE a2.job_id = c.job_id
           AND a2.worker_id = CASE WHEN u1.role = 'worker' THEN c.complainant_id ELSE c.accused_id END
         LIMIT 1)
    )
    WHERE 1=1
    """
    params: List[Any] = []

    if complaint_type == "payment_disputes":
        query += " AND c.complaint_type IN ('non_payment', 'unconfirmed_payment')"
    elif complaint_type and complaint_type != "all":
        query += " AND c.complaint_type = ?"
        params.append(complaint_type)

    if status and status != "all":
        query += " AND c.status = ?"
        params.append(status)

    query += " ORDER BY c.complaint_id DESC"

    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_complaints_by_user(user_id: int, as_complainant: bool = True, db_path: str = DEFAULT_DB_PATH) -> List[Dict[str, Any]]:
    """Fetches complaints lodged by or against a user."""
    conn = get_connection(db_path)
    cur = conn.cursor()
    col = "c.complainant_id" if as_complainant else "c.accused_id"
    cur.execute(f"""
    SELECT c.*, j.title as job_title, u.name as other_party_name, u.phone as other_party_phone
    FROM complaints c
    JOIN jobs j ON c.job_id = j.job_id
    JOIN users u ON {'c.accused_id' if as_complainant else 'c.complainant_id'} = u.user_id
    WHERE {col} = ?
    ORDER BY c.complaint_id DESC
    """, (user_id,))
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def review_complaint(
    complaint_id: int,
    new_status: str,
    admin_id: int,
    admin_notes: str = "",
    fault_party: Optional[str] = None,
    db_path: str = DEFAULT_DB_PATH,
) -> Dict[str, Any]:
    """
    Admin resolves a complaint with bilateral support:
    - fault_party == 'employer' (or default for 'non_payment'): Blacklists employer (is_blacklisted = 1).
    - fault_party == 'worker' (or default for 'no_show' / 'unconfirmed_payment'):
      Issues an active strike to the worker (>= 3 suspends worker), and if it is a
      payment dispute, marks the application's payment_status = 'confirmed'.
    """
    if new_status not in ("verified", "dismissed", "under_review"):
        raise ValueError("Invalid review status.")

    if fault_party is not None and fault_party not in ("employer", "worker"):
        raise ValueError("fault_party must be 'employer' or 'worker'.")

    conn = get_connection(db_path)
    cur = conn.cursor()

    cur.execute("""
    SELECT c.*, j.employer_id as job_employer_id,
           u1.role as complainant_role
    FROM complaints c
    JOIN jobs j ON c.job_id = j.job_id
    JOIN users u1 ON c.complainant_id = u1.user_id
    WHERE c.complaint_id = ?
    """, (complaint_id,))
    complaint = cur.fetchone()
    if not complaint:
        conn.close()
        raise ValueError("Complaint not found.")

    c_dict = dict(complaint)
    complaint_type = c_dict["complaint_type"]
    employer_id = c_dict["job_employer_id"]
    worker_id = c_dict["complainant_id"] if c_dict["complainant_role"] == "worker" else c_dict["accused_id"]

    app_id = c_dict.get("application_id")
    if not app_id:
        cur.execute(
            "SELECT application_id FROM applications WHERE job_id = ? AND worker_id = ? LIMIT 1",
            (c_dict["job_id"], worker_id),
        )
        app_row = cur.fetchone()
        app_id = app_row["application_id"] if app_row else None

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cur.execute("""
    UPDATE complaints
    SET status = ?, admin_notes = ?, reviewed_by = ?, reviewed_at = ?
    WHERE complaint_id = ?
    """, (new_status, admin_notes.strip(), admin_id, now, complaint_id))

    result_info = {
        "status": new_status,
        "complaint_type": complaint_type,
        "employer_blacklisted": False,
        "strike_issued": False,
        "worker_suspended": False,
        "payment_confirmed": False,
        "active_strikes": 0,
    }

    if new_status == "verified":
        target_fault = fault_party
        if target_fault is None:
            target_fault = "employer" if complaint_type == "non_payment" else "worker"

        if target_fault == "employer":
            cur.execute("UPDATE users SET is_blacklisted = 1 WHERE user_id = ?", (employer_id,))
            result_info["employer_blacklisted"] = True

        elif target_fault == "worker":
            reason_txt = (
                f"Verified No-Show complaint #{complaint_id}"
                if complaint_type == "no_show"
                else f"False non-payment / withheld confirmation on complaint #{complaint_id}"
            )
            cur.execute("""
            INSERT INTO strikes (worker_id, complaint_id, reason, is_active)
            VALUES (?, ?, ?, 1)
            """, (worker_id, complaint_id, reason_txt))
            result_info["strike_issued"] = True

            cur.execute("SELECT COUNT(*) as strike_count FROM strikes WHERE worker_id = ? AND is_active = 1", (worker_id,))
            strike_count = cur.fetchone()["strike_count"]
            result_info["active_strikes"] = strike_count

            if strike_count >= 3:
                cur.execute("UPDATE users SET is_suspended = 1 WHERE user_id = ?", (worker_id,))
                result_info["worker_suspended"] = True

            if complaint_type in ("non_payment", "unconfirmed_payment") and app_id:
                cur.execute("UPDATE applications SET payment_status = 'confirmed' WHERE application_id = ?", (app_id,))
                result_info["payment_confirmed"] = True

    conn.commit()
    conn.close()
    return result_info


# ==============================================================================
# STRIKES OPERATIONS
# ==============================================================================

def get_all_strikes(db_path: str = DEFAULT_DB_PATH) -> List[Dict[str, Any]]:
    """Fetches all strike records with worker and complaint details."""
    conn = get_connection(db_path)
    cur = conn.cursor()
    cur.execute("""
    SELECT s.*,
           u.name as worker_name, u.phone as worker_phone, u.is_suspended as worker_is_suspended,
           c.job_id, c.details as complaint_details, j.title as job_title
    FROM strikes s
    JOIN users u ON s.worker_id = u.user_id
    JOIN complaints c ON s.complaint_id = c.complaint_id
    JOIN jobs j ON c.job_id = j.job_id
    ORDER BY s.strike_id DESC
    """)
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_worker_strikes(worker_id: int, db_path: str = DEFAULT_DB_PATH) -> List[Dict[str, Any]]:
    """Fetches all strikes for a given worker."""
    conn = get_connection(db_path)
    cur = conn.cursor()
    cur.execute("""
    SELECT s.*, c.job_id, j.title as job_title
    FROM strikes s
    JOIN complaints c ON s.complaint_id = c.complaint_id
    JOIN jobs j ON c.job_id = j.job_id
    WHERE s.worker_id = ?
    ORDER BY s.strike_id DESC
    """, (worker_id,))
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def reverse_strike(strike_id: int, admin_id: Optional[int] = None, db_path: str = DEFAULT_DB_PATH) -> Dict[str, Any]:
    """
    Reverses an active strike.
    STRICT BACKEND ENFORCEMENT:
    If worker's active strike count drops below 3, suspension is automatically lifted (is_suspended = 0).
    """
    conn = get_connection(db_path)
    cur = conn.cursor()

    cur.execute("SELECT * FROM strikes WHERE strike_id = ?", (strike_id,))
    strike = cur.fetchone()
    if not strike:
        conn.close()
        raise ValueError("Strike record not found.")

    worker_id = strike["worker_id"]

    # Mark strike as inactive
    cur.execute("UPDATE strikes SET is_active = 0 WHERE strike_id = ?", (strike_id,))

    # Recalculate remaining active strikes for worker
    cur.execute("SELECT COUNT(*) as active_count FROM strikes WHERE worker_id = ? AND is_active = 1", (worker_id,))
    remaining_strikes = cur.fetchone()["active_count"]

    suspension_cleared = False
    if remaining_strikes < 3:
        cur.execute("UPDATE users SET is_suspended = 0 WHERE user_id = ?", (worker_id,))
        suspension_cleared = True

    conn.commit()
    conn.close()

    return {
        "strike_id": strike_id,
        "worker_id": worker_id,
        "remaining_active_strikes": remaining_strikes,
        "suspension_cleared": suspension_cleared,
    }


# ==============================================================================
# REVIEWS & RATINGS OPERATIONS
# ==============================================================================

def submit_review(
    job_id: int,
    employer_id: int,
    worker_id: int,
    rating: int,
    comment: Optional[str] = "",
    db_path: str = DEFAULT_DB_PATH,
) -> int:
    """
    Submits a 1-5 star review for an accepted worker on a job,
    and updates the application status to 'completed'.
    """
    try:
        rating_int = int(rating)
        if not (1 <= rating_int <= 5):
            raise ValueError()
    except (ValueError, TypeError):
        raise ValueError("Rating must be an integer between 1 and 5.")

    conn = get_connection(db_path)
    cur = conn.cursor()

    # Verify job exists and belongs to this employer
    cur.execute("SELECT employer_id, title FROM jobs WHERE job_id = ?", (job_id,))
    job = cur.fetchone()
    if not job:
        conn.close()
        raise ValueError("Job listing not found.")

    if job["employer_id"] != employer_id:
        conn.close()
        raise ValueError("Unauthorized: this job listing does not belong to your account.")

    # Verify worker application exists for this job
    cur.execute(
        "SELECT application_id, status FROM applications WHERE job_id = ? AND worker_id = ?",
        (job_id, worker_id),
    )
    app_row = cur.fetchone()
    if not app_row:
        conn.close()
        raise ValueError("Application record not found for this worker and job.")

    clean_comment = comment.strip() if comment else ""

    try:
        cur.execute(
            """
            INSERT INTO reviews (job_id, employer_id, worker_id, rating, comment)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(job_id, worker_id) DO UPDATE SET
                rating = excluded.rating,
                comment = excluded.comment,
                created_at = CURRENT_TIMESTAMP
            """,
            (job_id, employer_id, worker_id, rating_int, clean_comment),
        )
        review_id = cur.lastrowid

        # Update application status to 'completed'
        cur.execute(
            "UPDATE applications SET status = 'completed' WHERE job_id = ? AND worker_id = ?",
            (job_id, worker_id),
        )

        conn.commit()
        return review_id
    except sqlite3.IntegrityError as e:
        conn.close()
        raise ValueError(f"Review submission error: {e}")
    finally:
        conn.close()


def get_worker_rating(worker_id: int, db_path: str = DEFAULT_DB_PATH) -> WorkerRating:
    """Returns the average rating (rounded to 1 decimal) and total review count for a worker."""
    conn = get_connection(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT ROUND(AVG(rating), 1) as avg_rating, COUNT(*) as review_count
        FROM reviews
        WHERE worker_id = ?
        """,
        (worker_id,),
    )
    row = cur.fetchone()
    conn.close()

    if row and row["review_count"] > 0:
        return WorkerRating(round(float(row["avg_rating"]), 1), int(row["review_count"]))
    return WorkerRating(None, 0)


def get_worker_reviews(worker_id: int, db_path: str = DEFAULT_DB_PATH) -> List[Dict[str, Any]]:
    """Fetches all reviews received by a worker, joined with employer name and job title."""
    conn = get_connection(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT r.*, u.name as employer_name, j.title as job_title
        FROM reviews r
        JOIN users u ON r.employer_id = u.user_id
        JOIN jobs j ON r.job_id = j.job_id
        WHERE r.worker_id = ?
        ORDER BY r.review_id DESC
        """,
        (worker_id,),
    )
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ==============================================================================
# ADMIN METRICS
# ==============================================================================

def get_admin_metrics(db_path: str = DEFAULT_DB_PATH) -> Dict[str, Any]:
    """Calculates comprehensive system statistics for the Admin Console."""
    conn = get_connection(db_path)
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) as c FROM users WHERE role = 'worker'")
    total_workers = cur.fetchone()["c"]

    cur.execute("SELECT COUNT(*) as c FROM users WHERE role = 'employer'")
    total_employers = cur.fetchone()["c"]

    cur.execute("SELECT COUNT(*) as c FROM jobs")
    total_jobs = cur.fetchone()["c"]

    cur.execute("SELECT COUNT(*) as c FROM jobs WHERE status = 'open'")
    open_jobs = cur.fetchone()["c"]

    cur.execute("SELECT COUNT(*) as c FROM applications")
    total_applications = cur.fetchone()["c"]

    cur.execute("SELECT COUNT(*) as c FROM complaints WHERE status = 'submitted'")
    pending_complaints = cur.fetchone()["c"]

    cur.execute("SELECT COUNT(*) as c FROM complaints WHERE complaint_type IN ('non_payment', 'unconfirmed_payment') AND status = 'submitted'")
    pending_wage_disputes = cur.fetchone()["c"]

    cur.execute("SELECT COUNT(*) as c FROM complaints WHERE complaint_type = 'no_show' AND status = 'submitted'")
    pending_no_show_disputes = cur.fetchone()["c"]

    cur.execute("SELECT COUNT(*) as c FROM users WHERE is_blacklisted = 1")
    blacklisted_employers = cur.fetchone()["c"]

    cur.execute("SELECT COUNT(*) as c FROM users WHERE is_suspended = 1")
    suspended_workers = cur.fetchone()["c"]

    cur.execute("SELECT COUNT(*) as c FROM strikes WHERE is_active = 1")
    active_strikes = cur.fetchone()["c"]

    conn.close()

    return {
        "total_workers": total_workers,
        "total_employers": total_employers,
        "total_jobs": total_jobs,
        "open_jobs": open_jobs,
        "total_applications": total_applications,
        "pending_complaints": pending_complaints,
        "pending_wage_disputes": pending_wage_disputes,
        "pending_no_show_disputes": pending_no_show_disputes,
        "blacklisted_employers": blacklisted_employers,
        "suspended_workers": suspended_workers,
        "active_strikes": active_strikes,
    }

