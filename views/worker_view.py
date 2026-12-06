"""
Worker View for Local Hire.
Features Job Feed with Haversine distance calculations, filtering, sorting,
application status tracking, strike awareness, and wage-theft dispute reporting.
"""

import os
import sys
import threading

# Ensure project root directory is on sys.path so direct file execution works
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from typing import Any, Dict, List, Optional
import customtkinter as ctk

import database
from coordinates import (
    DISTRICTS,
    LOCALITIES_BY_DISTRICT,
    calculate_distance,
    format_distance,
    format_accuracy_label,
    resolve_coordinates,
    search_osm_location,
    validate_kerala_coordinates,
    JOB_CATEGORIES,
)
from views.base_view import (
    BaseView,
    TABVIEW_STYLE,
    COLOR_CARD,
    COLOR_CARD_ALT,
    COLOR_CARD_HOVER,
    COLOR_BORDER,
    COLOR_INPUT_BG,
    COLOR_PRIMARY,
    COLOR_PRIMARY_HOVER,
    COLOR_SECONDARY,
    COLOR_SECONDARY_HOVER,
    COLOR_BTN_SECONDARY_BG,
    COLOR_BTN_SECONDARY_HOVER,
    COLOR_BTN_SECONDARY_BORDER,
    COLOR_MUTED_TEXT,
    COLOR_TITLE_TEXT,
    COLOR_BODY_TEXT,
    COLOR_SUCCESS,
    COLOR_SUCCESS_HOVER,
    COLOR_WARNING,
    COLOR_DANGER,
    COLOR_DANGER_HOVER,
    FONT_TITLE,
    FONT_SECTION,
    FONT_CARD_TITLE,
    FONT_BODY,
    FONT_BODY_BOLD,
    FONT_SMALL,
    FONT_SMALL_BOLD,
    FONT_BADGE,
)


class WorkerView(BaseView):
    """Main dashboard interface for Job Seekers / Workers."""

    def __init__(self, master: Any, app: Any, **kwargs: Any) -> None:
        super().__init__(master, app, **kwargs)
        self.pack(fill="both", expand=True)

        self._build_ui()

    def _build_ui(self) -> None:
        """Builds header, navigation tabview, and content panes."""
        # Top Header Ribbon
        self.create_header(
            title="Worker Dashboard",
            subtitle="Browse nearby verified shifts, track applications, and protect your wages.",
        )

        user = self.app.session.current_user
        if not user:
            return

        # Suspension Alert Banner if suspended
        if user.get("is_suspended", 0) == 1:
            susp_frame = ctk.CTkFrame(
                self,
                fg_color="#450a0a",
                border_width=1,
                border_color=COLOR_DANGER,
                corner_radius=10,
            )
            susp_frame.pack(fill="x", padx=20, pady=(0, 10))

            lbl = ctk.CTkLabel(
                susp_frame,
                text="⚠️ ACCOUNT SUSPENDED: You have accumulated 3 active strikes for verified employer no-shows. "
                     "New job applications are temporarily disabled. Review your record below or contact support.",
                font=FONT_BODY_BOLD,
                text_color="#fca5a5",
            )
            lbl.pack(padx=16, pady=10)

        # Tabview for Navigation
        self.tabview = ctk.CTkTabview(
            self,
            **TABVIEW_STYLE,
        )
        self.tabview.pack(fill="both", expand=True, padx=20, pady=(0, 14))

        self.tab_feed = self.tabview.add("  Browse Shifts  ")
        self.tab_applications = self.tabview.add("  My Applications  ")
        self.tab_disputes = self.tabview.add("  Account Standing & Reviews  ")

        self._build_job_feed_tab()
        self._build_applications_tab()
        self._build_disputes_tab()

    # ==========================================================================
    # TAB 1: BROWSE JOBS (JOB FEED)
    # ==========================================================================
    def _build_job_feed_tab(self) -> None:
        tab = self.tab_feed

        # Filters Ribbon
        filter_bar = ctk.CTkFrame(
            tab,
            fg_color=COLOR_CARD,
            corner_radius=12,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        filter_bar.pack(fill="x", padx=6, pady=(6, 10))

        bar_inner = ctk.CTkFrame(filter_bar, fg_color="transparent")
        bar_inner.pack(fill="x", padx=12, pady=10)

        row_top = ctk.CTkFrame(bar_inner, fg_color="transparent")
        row_top.pack(fill="x")

        # District Filter (All 14 Kerala Districts)
        d_frame = ctk.CTkFrame(row_top, fg_color="transparent")
        d_frame.pack(side="left", padx=(0, 10))
        ctk.CTkLabel(d_frame, text="District", font=FONT_SMALL_BOLD, text_color=COLOR_MUTED_TEXT).pack(anchor="w")
        self.district_filter = ctk.CTkOptionMenu(
            d_frame,
            values=["All Districts"] + DISTRICTS,
            command=lambda _: self.refresh_job_feed(),
            width=150,
            height=36,
            font=FONT_SMALL,
            fg_color=COLOR_INPUT_BG,
            button_color=COLOR_PRIMARY,
            button_hover_color=COLOR_PRIMARY_HOVER,
            corner_radius=8,
        )
        self.district_filter.pack()

        # Category Filter
        cat_frame = ctk.CTkFrame(row_top, fg_color="transparent")
        cat_frame.pack(side="left", padx=(0, 10))
        ctk.CTkLabel(cat_frame, text="Category", font=FONT_SMALL_BOLD, text_color=COLOR_MUTED_TEXT).pack(anchor="w")
        self.cat_filter = ctk.CTkOptionMenu(
            cat_frame,
            values=["All Categories"] + JOB_CATEGORIES,
            command=lambda _: self.refresh_job_feed(),
            width=140,
            height=36,
            font=FONT_SMALL,
            fg_color=COLOR_INPUT_BG,
            button_color=COLOR_PRIMARY,
            button_hover_color=COLOR_PRIMARY_HOVER,
            corner_radius=8,
        )
        self.cat_filter.pack()

        # Distance Filter
        dist_frame = ctk.CTkFrame(row_top, fg_color="transparent")
        dist_frame.pack(side="left", padx=(0, 10))
        ctk.CTkLabel(dist_frame, text="Proximity Radius", font=FONT_SMALL_BOLD, text_color=COLOR_MUTED_TEXT).pack(anchor="w")
        self.dist_filter = ctk.CTkOptionMenu(
            dist_frame,
            values=["All Distances", "Within 5 km", "Within 10 km", "Within 25 km", "Within 50 km"],
            command=lambda _: self.refresh_job_feed(),
            width=135,
            height=36,
            font=FONT_SMALL,
            fg_color=COLOR_INPUT_BG,
            button_color=COLOR_PRIMARY,
            button_hover_color=COLOR_PRIMARY_HOVER,
            corner_radius=8,
        )
        self.dist_filter.pack()

        # Sort Filter
        sort_frame = ctk.CTkFrame(row_top, fg_color="transparent")
        sort_frame.pack(side="left", padx=(0, 10))
        ctk.CTkLabel(sort_frame, text="Sort By", font=FONT_SMALL_BOLD, text_color=COLOR_MUTED_TEXT).pack(anchor="w")
        self.sort_filter = ctk.CTkOptionMenu(
            sort_frame,
            values=["Nearest First", "Highest Payment", "Soonest Date"],
            command=lambda _: self.refresh_job_feed(),
            width=145,
            height=36,
            font=FONT_SMALL,
            fg_color=COLOR_INPUT_BG,
            button_color=COLOR_PRIMARY,
            button_hover_color=COLOR_PRIMARY_HOVER,
            corner_radius=8,
        )
        self.sort_filter.pack()

        # Refresh Action Button
        btn_refresh = ctk.CTkButton(
            row_top,
            text="🔄 Refresh",
            width=95,
            height=36,
            font=FONT_SMALL_BOLD,
            fg_color=COLOR_BTN_SECONDARY_BG,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            corner_radius=8,
            command=self.refresh_job_feed,
        )
        btn_refresh.pack(side="right", pady=(16, 0))

        # Update My Location Button
        btn_loc = ctk.CTkButton(
            row_top,
            text="📍 My Location",
            width=110,
            height=36,
            font=FONT_SMALL_BOLD,
            fg_color=COLOR_BTN_SECONDARY_BG,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            corner_radius=8,
            command=self._open_location_modal,
        )
        btn_loc.pack(side="right", padx=(0, 8), pady=(16, 0))

        # Bottom Filter Row: Hide Closed Shifts Toggle
        row_bot = ctk.CTkFrame(bar_inner, fg_color="transparent")
        row_bot.pack(fill="x", pady=(8, 0))

        self.hide_closed_var = ctk.BooleanVar(value=False)
        self.hide_closed_chk = ctk.CTkCheckBox(
            row_bot,
            text="Hide Closed Shifts",
            variable=self.hide_closed_var,
            command=self.refresh_job_feed,
            font=FONT_SMALL_BOLD,
            text_color=COLOR_BODY_TEXT,
            fg_color=COLOR_PRIMARY,
            hover_color=COLOR_PRIMARY_HOVER,
            border_color="#475569",
            corner_radius=6,
        )
        self.hide_closed_chk.pack(side="left")

        # Scrollable Feed Container
        self.feed_scroll = ctk.CTkScrollableFrame(
            tab,
            fg_color="transparent",
            scrollbar_button_color="#1e293b",
            scrollbar_button_hover_color="#334155",
        )
        self.feed_scroll.pack(fill="both", expand=True, padx=2, pady=2)

        self.refresh_job_feed()

    def refresh_job_feed(self) -> None:
        """Fetches open jobs, applies distance calculation and filters, renders modern job cards."""
        for widget in self.feed_scroll.winfo_children():
            widget.destroy()

        user = self.app.session.current_user
        if not user:
            return

        worker_loc = user.get("locality", "")
        worker_lat = user.get("latitude")
        worker_lon = user.get("longitude")
        worker_id = user["user_id"]

        # Fetch open and closed jobs so workers can see CLOSED status
        jobs = [j for j in database.get_jobs(status="all") if j["status"] in ("open", "closed")]

        # Fetch worker's existing applications to reflect status
        my_apps = database.get_worker_applications(worker_id)
        applied_job_ids = {a["job_id"]: a["status"] for a in my_apps}

        # Calculate distances
        processed_jobs = []
        for job in jobs:
            dist = calculate_distance(
                worker_loc,
                job["locality"],
                coords1=(worker_lat, worker_lon),
                coords2=(job.get("latitude"), job.get("longitude")),
            )
            processed_jobs.append({
                **job,
                "distance_km": dist,
            })

        # Apply District Filter
        dist_name_choice = self.district_filter.get()
        if dist_name_choice != "All Districts":
            processed_jobs = [j for j in processed_jobs if j.get("district") == dist_name_choice]

        # Apply Category Filter
        cat_choice = self.cat_filter.get()
        if cat_choice != "All Categories":
            processed_jobs = [j for j in processed_jobs if j["category"] == cat_choice]

        # Apply Hide Closed Toggle
        if self.hide_closed_var.get():
            processed_jobs = [j for j in processed_jobs if j.get("status") == "open"]

        # Apply Distance Filter
        dist_choice = self.dist_filter.get()
        if dist_choice == "Within 5 km":
            processed_jobs = [j for j in processed_jobs if j["distance_km"] is not None and j["distance_km"] <= 5.0]
        elif dist_choice == "Within 10 km":
            processed_jobs = [j for j in processed_jobs if j["distance_km"] is not None and j["distance_km"] <= 10.0]
        elif dist_choice == "Within 25 km":
            processed_jobs = [j for j in processed_jobs if j["distance_km"] is not None and j["distance_km"] <= 25.0]
        elif dist_choice == "Within 50 km":
            processed_jobs = [j for j in processed_jobs if j["distance_km"] is not None and j["distance_km"] <= 50.0]

        # Apply Sorting
        sort_choice = self.sort_filter.get()
        if sort_choice == "Nearest First":
            processed_jobs.sort(key=lambda j: j["distance_km"] if j["distance_km"] is not None else 99999.0)
        elif sort_choice in ("Highest Payment", "Highest Pay"):
            processed_jobs.sort(key=lambda j: j["payment"], reverse=True)
        elif sort_choice == "Soonest Date":
            processed_jobs.sort(key=lambda j: (j.get("job_date", "9999-99-99"), j.get("start_time", "23:59")))
        elif sort_choice == "Newest First":
            processed_jobs.sort(key=lambda j: j["job_id"], reverse=True)

        if not processed_jobs:
            empty_card = self.create_empty_state(
                self.feed_scroll,
                title="No Matching Shifts",
                subtitle="No shifts match your current district, category, or distance filters. Reset filters to view all available shifts.",
                icon="🔍",
            )
            ctk.CTkButton(
                empty_card,
                text="Reset Filters",
                font=FONT_BODY_BOLD,
                width=140,
                height=36,
                fg_color=COLOR_PRIMARY,
                hover_color=COLOR_PRIMARY_HOVER,
                corner_radius=8,
                command=self._reset_feed_filters,
            ).pack(pady=(0, 20))
            return

        # Render Job Cards
        for job in processed_jobs:
            self._render_job_card(job, applied_status=applied_job_ids.get(job["job_id"]))

    def _reset_feed_filters(self) -> None:
        """Resets all Browse Shifts filters and refreshes the feed."""
        self.district_filter.set("All Districts")
        self.cat_filter.set("All Categories")
        self.dist_filter.set("All Distances")
        self.sort_filter.set("Nearest First")
        self.hide_closed_var.set(False)
        self.refresh_job_feed()

    def _render_job_card(self, job: Dict[str, Any], applied_status: Optional[str]) -> None:
        """Renders an individual job card with visual tokens and quick action button."""
        user = self.app.session.current_user
        is_suspended = bool(user and user.get("is_suspended", 0) == 1)

        card = ctk.CTkFrame(
            self.feed_scroll,
            fg_color=COLOR_CARD_ALT,
            corner_radius=12,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        card.pack(fill="x", padx=6, pady=6)

        # Content Grid
        content = ctk.CTkFrame(card, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=16, pady=14)

        # Top row: Title, Category Badge, Pay Chip
        top_row = ctk.CTkFrame(content, fg_color="transparent")
        top_row.pack(fill="x")

        # Left title + Category chip
        title_box = ctk.CTkFrame(top_row, fg_color="transparent")
        title_box.pack(side="left")

        ctk.CTkLabel(
            title_box,
            text=job["title"],
            font=FONT_CARD_TITLE,
            text_color=COLOR_TITLE_TEXT,
        ).pack(side="left")

        cat_badge = ctk.CTkLabel(
            title_box,
            text=f" {job['category']} ",
            font=FONT_BADGE,
            fg_color=COLOR_CARD_ALT,
            text_color="#93c5fd",
            corner_radius=6,
        )
        cat_badge.pack(side="left", padx=10)

        if job.get("status") == "closed":
            ctk.CTkLabel(
                title_box,
                text=" CLOSED ",
                font=FONT_BADGE,
                fg_color="#78350f",
                text_color="#fbbf24",
                corner_radius=6,
            ).pack(side="left", padx=(0, 6))

        # Right Pay Tag (Prominent Emerald Pill)
        pay_box = ctk.CTkFrame(top_row, fg_color="#064e3b", corner_radius=8, border_width=1, border_color="#059669")
        pay_box.pack(side="right")

        pay_inner = ctk.CTkFrame(pay_box, fg_color="transparent")
        pay_inner.pack(padx=10, pady=4)

        ctk.CTkLabel(
            pay_inner,
            text=f"₹{job['payment']:.0f}",
            font=("Segoe UI", 16, "bold"),
            text_color="#34d399",
        ).pack(side="left")
        ctk.CTkLabel(pay_inner, text=" / shift", font=FONT_SMALL, text_color="#a7f3d0").pack(side="left", padx=(2, 0))

        # Middle row: Employer, Locality, Proximity, Shift Date & Timing
        mid_row = ctk.CTkFrame(content, fg_color="transparent")
        mid_row.pack(fill="x", pady=(10, 8))

        dist_km = job.get("distance_km")
        dist_str = format_distance(dist_km)

        # Proximity color token
        if dist_km is not None and dist_km <= 5.0:
            p_bg, p_fg = "#064e3b", "#34d399"
        elif dist_km is not None and dist_km <= 15.0:
            p_bg, p_fg = "#0c4a6e", "#38bdf8"
        else:
            p_bg, p_fg = "#1e293b", "#94a3b8"

        tags_line = ctk.CTkFrame(mid_row, fg_color="transparent")
        tags_line.pack(anchor="w")

        # Proximity chip
        ctk.CTkLabel(
            tags_line,
            text=f" 📍 {job['locality']} ({dist_str}) ",
            font=FONT_BADGE,
            fg_color=p_bg,
            text_color=p_fg,
            corner_radius=6,
        ).pack(side="left", padx=(0, 8))

        # Schedule chip
        ctk.CTkLabel(
            tags_line,
            text=f" 🕒 {job['job_date']}  |  {job['start_time']} - {job['end_time']} ",
            font=FONT_BADGE,
            fg_color=COLOR_CARD_ALT,
            text_color=COLOR_BODY_TEXT,
            corner_radius=6,
        ).pack(side="left", padx=(0, 8))

        # Multi-slot vacancy progress chip
        vacancies = int(job.get("vacancies") or 1)
        accepted_cnt = int(job.get("accepted_count") or 0)
        spot_bg = "#064e3b" if accepted_cnt < vacancies else "#78350f"
        spot_fg = "#34d399" if accepted_cnt < vacancies else "#fbbf24"
        ctk.CTkLabel(
            tags_line,
            text=f" 👥 {accepted_cnt} / {vacancies} spots filled ",
            font=FONT_BADGE,
            fg_color=spot_bg,
            text_color=spot_fg,
            corner_radius=6,
        ).pack(side="left")

        # Employer details
        emp_info = f"Employer: {job['employer_name']}  •  District: {job.get('district', 'Kerala')}"
        ctk.CTkLabel(mid_row, text=emp_info, font=FONT_SMALL, text_color=COLOR_MUTED_TEXT).pack(anchor="w", pady=(6, 0))

        # Bottom row: Action Buttons
        bot_row = ctk.CTkFrame(content, fg_color="transparent")
        bot_row.pack(fill="x", pady=(4, 0))

        worker_label = user.get("locality", "My Location") if user else "My Location"
        worker_lat = user.get("latitude") if user else None
        worker_lon = user.get("longitude") if user else None

        map_btn = ctk.CTkButton(
            bot_row,
            text="🗺️ View Map",
            font=FONT_SMALL_BOLD,
            width=105,
            height=34,
            fg_color=COLOR_BTN_SECONDARY_BG,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            corner_radius=8,
            command=lambda j=job, wl=worker_label, wla=worker_lat, wlo=worker_lon: self.show_map_preview_modal(
                worker_label=wl,
                worker_lat=wla,
                worker_lon=wlo,
                job_label=j["locality"],
                job_lat=j.get("latitude"),
                job_lon=j.get("longitude"),
                title=f"Map Overview — {j['title']}",
            ),
        )
        map_btn.pack(side="left")

        if applied_status:
            status_colors = {
                "pending": (COLOR_WARNING, "#ffffff"),
                "accepted": (COLOR_SUCCESS, "#ffffff"),
                "rejected": (COLOR_DANGER, "#ffffff"),
                "completed": ("#7c3aed", "#ffffff"),
            }
            bg_col, fg_col = status_colors.get(applied_status, (COLOR_SECONDARY, "#ffffff"))
            btn_text = f"✓ Applied ({applied_status.capitalize()})"
            applied_btn = ctk.CTkButton(
                bot_row,
                text=btn_text,
                font=FONT_SMALL_BOLD,
                width=150,
                height=34,
                fg_color=bg_col,
                text_color=fg_col,
                corner_radius=8,
                state="disabled",
            )
            applied_btn.pack(side="right")
        elif job.get("status") != "open":
            closed_btn = ctk.CTkButton(
                bot_row,
                text="Listing Closed",
                font=FONT_SMALL_BOLD,
                width=140,
                height=34,
                fg_color=COLOR_SECONDARY,
                text_color="#cbd5e1",
                corner_radius=8,
                state="disabled",
            )
            closed_btn.pack(side="right")
        elif is_suspended:
            susp_btn = ctk.CTkButton(
                bot_row,
                text="Account Suspended",
                font=FONT_SMALL_BOLD,
                width=160,
                height=34,
                fg_color=COLOR_DANGER,
                corner_radius=8,
                state="disabled",
            )
            susp_btn.pack(side="right")
        else:
            apply_btn = ctk.CTkButton(
                bot_row,
                text="Quick Apply",
                font=FONT_BODY_BOLD,
                width=130,
                height=34,
                fg_color=COLOR_PRIMARY,
                hover_color=COLOR_PRIMARY_HOVER,
                corner_radius=8,
                command=lambda jid=job["job_id"], jtitle=job["title"]: self._handle_apply(jid, jtitle),
            )
            apply_btn.pack(side="right")

    def _handle_apply(self, job_id: int, job_title: str) -> None:
        """Handles worker application submission."""
        user = self.app.session.current_user
        if not user:
            return

        try:
            database.apply_for_job(job_id=job_id, worker_id=user["user_id"])
            self.show_alert(
                title="Application Sent",
                message=f"You have successfully applied for '{job_title}'. The employer has been notified.",
            )
            self.refresh_job_feed()
            self.refresh_applications()
        except ValueError as e:
            self.show_alert(title="Application Blocked", message=str(e), is_error=True)
            self.app.session.refresh()
            self.refresh_job_feed()

    # ==========================================================================
    # TAB 2: MY APPLICATIONS
    # ==========================================================================
    def _build_applications_tab(self) -> None:
        tab = self.tab_applications

        # Top Bar
        bar = ctk.CTkFrame(tab, fg_color="transparent")
        bar.pack(fill="x", padx=8, pady=(6, 10))

        ctk.CTkLabel(
            bar,
            text="Track and manage all your active and past job applications.",
            font=FONT_BODY,
            text_color=COLOR_MUTED_TEXT,
        ).pack(side="left")

        ctk.CTkButton(
            bar,
            text="🔄 Refresh",
            width=90,
            height=32,
            font=FONT_SMALL_BOLD,
            fg_color=COLOR_BTN_SECONDARY_BG,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            corner_radius=8,
            command=self.refresh_applications,
        ).pack(side="right")

        self.apps_scroll = ctk.CTkScrollableFrame(
            tab,
            fg_color="transparent",
            scrollbar_button_color="#1e293b",
            scrollbar_button_hover_color="#334155",
        )
        self.apps_scroll.pack(fill="both", expand=True, padx=2, pady=2)

        self.refresh_applications()

    def refresh_applications(self) -> None:
        """Fetches and displays applications for this worker."""
        for widget in self.apps_scroll.winfo_children():
            widget.destroy()

        user = self.app.session.current_user
        if not user:
            return

        applications = database.get_worker_applications(user["user_id"])

        if not applications:
            self.create_empty_state(
                self.apps_scroll,
                title="No Applications Yet",
                subtitle="You have not applied for any jobs yet. Browse open positions in 'Browse Shifts' to find nearby work!",
                icon="📋",
            )
            return

        for app_row in applications:
            self._render_application_card(app_row)

    def _render_application_card(self, app_row: Dict[str, Any]) -> None:
        card = ctk.CTkFrame(
            self.apps_scroll,
            fg_color=COLOR_CARD_ALT,
            corner_radius=12,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        card.pack(fill="x", padx=6, pady=6)

        content = ctk.CTkFrame(card, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=16, pady=12)

        # Header: Job title and status badge
        top_row = ctk.CTkFrame(content, fg_color="transparent")
        top_row.pack(fill="x")

        ctk.CTkLabel(top_row, text=app_row["job_title"], font=FONT_CARD_TITLE, text_color=COLOR_TITLE_TEXT).pack(side="left")

        status = app_row["status"]
        job_status = app_row.get("job_status", "open")

        if status == "pending" and job_status == "closed":
            badge_text = "POSITION FILLED"
            bg_col, fg_col = "#78350f", "#fbbf24"
        elif status == "pending" and job_status == "cancelled":
            badge_text = "SHIFT CANCELLED"
            bg_col, fg_col = COLOR_DANGER, "#ffffff"
        else:
            status_colors = {
                "pending": (COLOR_WARNING, "#ffffff"),
                "accepted": (COLOR_SUCCESS, "#ffffff"),
                "rejected": (COLOR_DANGER, "#ffffff"),
                "completed": ("#7c3aed", "#ffffff"),
            }
            bg_col, fg_col = status_colors.get(status, (COLOR_SECONDARY, "#ffffff"))
            badge_text = status.upper()

        badge = ctk.CTkLabel(
            top_row,
            text=f" {badge_text} ",
            font=FONT_BADGE,
            fg_color=bg_col,
            text_color=fg_col,
            corner_radius=6,
        )
        badge.pack(side="right")

        # Details row
        info_row = ctk.CTkFrame(content, fg_color="transparent")
        info_row.pack(fill="x", pady=(8, 4))

        emp_contact = f"Employer: {app_row['employer_name']}"
        if status in ("accepted", "completed"):
            emp_contact += f"  (📞 Phone: {app_row['employer_phone']})"

        ctk.CTkLabel(info_row, text=emp_contact, font=FONT_SMALL_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w")

        timing = f"📅 {app_row['job_date']}  |  🕒 {app_row['start_time']} - {app_row['end_time']}  |  📍 {app_row['job_locality']}"
        ctk.CTkLabel(info_row, text=timing, font=FONT_SMALL, text_color=COLOR_MUTED_TEXT).pack(anchor="w", pady=(3, 0))

        # Bottom row: Agreed Pay, Payment Status & Actions
        bot_row = ctk.CTkFrame(content, fg_color="transparent")
        bot_row.pack(fill="x", pady=(8, 0))

        ctk.CTkLabel(
            bot_row,
            text=f"Agreed Shift Pay: ₹{app_row['payment']:.0f}",
            font=FONT_BODY_BOLD,
            text_color=COLOR_SUCCESS,
        ).pack(side="left")

        p_status = app_row.get("payment_status", "unpaid")
        proof_path = app_row.get("payment_proof_path")

        if status in ("accepted", "completed"):
            p_badge_map = {
                "unpaid": ("UNPAID", "#78350f", "#fbbf24"),
                "pending_confirmation": ("PENDING CONFIRMATION", "#78350f", "#fbbf24"),
                "confirmed": ("✓ Paid & Confirmed", "#064e3b", "#34d399"),
                "disputed": ("PAYMENT DISPUTED", COLOR_DANGER, "#ffffff"),
            }
            p_txt, p_bg, p_fg = p_badge_map.get(p_status, ("UNPAID", "#78350f", "#fbbf24"))
            ctk.CTkLabel(
                bot_row,
                text=f" {p_txt} ",
                font=FONT_BADGE,
                fg_color=p_bg,
                text_color=p_fg,
                corner_radius=6,
            ).pack(side="left", padx=(10, 0))

        user = self.app.session.current_user
        worker_label = user.get("locality", "My Location") if user else "My Location"
        worker_lat = user.get("latitude") if user else None
        worker_lon = user.get("longitude") if user else None

        # Payment Verification & Dispute Controls
        if status in ("accepted", "completed"):
            if p_status == "pending_confirmation":
                ctk.CTkButton(
                    bot_row,
                    text="Report Issue",
                    font=FONT_SMALL_BOLD,
                    width=105,
                    height=32,
                    fg_color=COLOR_BTN_SECONDARY_BG,
                    hover_color=COLOR_DANGER,
                    border_width=1,
                    border_color=COLOR_BTN_SECONDARY_BORDER,
                    corner_radius=8,
                    command=lambda ar=app_row: self._open_dispute_modal(ar),
                ).pack(side="right")

                ctk.CTkButton(
                    bot_row,
                    text="✓ Confirm Payment Received",
                    font=FONT_SMALL_BOLD,
                    width=185,
                    height=32,
                    fg_color=COLOR_SUCCESS,
                    hover_color=COLOR_SUCCESS_HOVER,
                    corner_radius=8,
                    command=lambda ar=app_row: self._handle_confirm_payment(ar),
                ).pack(side="right", padx=(0, 6))

                ctk.CTkButton(
                    bot_row,
                    text="🖼️ View Payment Proof",
                    font=FONT_SMALL_BOLD,
                    width=145,
                    height=32,
                    fg_color=COLOR_PRIMARY,
                    hover_color=COLOR_PRIMARY_HOVER,
                    corner_radius=8,
                    command=lambda pp=proof_path, ar=app_row: self.show_image_preview_modal(
                        title=f"Payment Proof — {ar['job_title']}",
                        image_path=pp,
                        subtitle=f"Employer: {ar['employer_name']}  •  Agreed Pay: ₹{ar['payment']:.0f}",
                    ),
                ).pack(side="right", padx=(0, 6))
            elif p_status == "unpaid":
                ctk.CTkButton(
                    bot_row,
                    text="Report Non-Payment",
                    font=FONT_SMALL_BOLD,
                    width=145,
                    height=32,
                    fg_color=COLOR_BTN_SECONDARY_BG,
                    hover_color=COLOR_DANGER,
                    border_width=1,
                    border_color=COLOR_BTN_SECONDARY_BORDER,
                    corner_radius=8,
                    command=lambda ar=app_row: self._open_dispute_modal(ar),
                ).pack(side="right")
            elif proof_path:
                ctk.CTkButton(
                    bot_row,
                    text="🖼️ View Proof",
                    font=FONT_SMALL_BOLD,
                    width=105,
                    height=32,
                    fg_color=COLOR_BTN_SECONDARY_BG,
                    hover_color=COLOR_BTN_SECONDARY_HOVER,
                    border_width=1,
                    border_color=COLOR_BTN_SECONDARY_BORDER,
                    corner_radius=8,
                    command=lambda pp=proof_path, ar=app_row: self.show_image_preview_modal(
                        title=f"Payment Proof — {ar['job_title']}",
                        image_path=pp,
                        subtitle=f"Employer: {ar['employer_name']}  •  Agreed Pay: ₹{ar['payment']:.0f}",
                    ),
                ).pack(side="right")
        elif status == "pending" and job_status == "open":
            withdraw_btn = ctk.CTkButton(
                bot_row,
                text="Withdraw",
                font=FONT_SMALL_BOLD,
                width=105,
                height=32,
                fg_color=COLOR_BTN_SECONDARY_BG,
                hover_color=COLOR_DANGER,
                border_width=1,
                border_color=COLOR_BTN_SECONDARY_BORDER,
                corner_radius=8,
                command=lambda ar=app_row: self._handle_withdraw_application(ar),
            )
            withdraw_btn.pack(side="right")

        ctk.CTkButton(
            bot_row,
            text="🗺️ View Map",
            font=FONT_SMALL_BOLD,
            width=100,
            height=32,
            fg_color=COLOR_BTN_SECONDARY_BG,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            corner_radius=8,
            command=lambda ar=app_row, wl=worker_label, wla=worker_lat, wlo=worker_lon: self.show_map_preview_modal(
                worker_label=wl,
                worker_lat=wla,
                worker_lon=wlo,
                job_label=ar["job_locality"],
                job_lat=ar.get("job_latitude"),
                job_lon=ar.get("job_longitude"),
                title=f"Map Overview — {ar['job_title']}",
            ),
        ).pack(side="right", padx=(0, 8))

    def _handle_withdraw_application(self, app_row: Dict[str, Any]) -> None:
        """Confirms and withdraws a worker's pending application."""
        user = self.app.session.current_user
        if not user:
            return

        def do_withdraw() -> None:
            try:
                database.withdraw_application(app_row["application_id"], user["user_id"])
                self.refresh_applications()
                self.refresh_job_feed()
                self.show_alert(
                    "Application Withdrawn",
                    f"Your application for '{app_row['job_title']}' has been withdrawn.",
                )
            except ValueError as e:
                self.show_alert("Withdraw Failed", str(e), is_error=True)

        self.show_confirm_dialog(
            title="Withdraw Application",
            message=f"Are you sure you want to withdraw your application for '{app_row['job_title']}'?",
            confirm_text="Yes, Withdraw",
            is_danger=True,
            on_confirm=do_withdraw,
        )

    def _handle_confirm_payment(self, app_row: Dict[str, Any]) -> None:
        """Confirms receipt of payment after worker inspects screenshot proof."""
        user = self.app.session.current_user
        if not user:
            return

        def do_confirm() -> None:
            try:
                database.confirm_payment_received(app_row["application_id"], user["user_id"])
                self.refresh_applications()
                self.show_alert(
                    "Payment Confirmed",
                    f"You confirmed receiving ₹{app_row['payment']:.0f} for '{app_row['job_title']}'.",
                )
            except ValueError as e:
                self.show_alert("Confirmation Failed", str(e), is_error=True)

        self.show_confirm_dialog(
            title="Confirm Payment Received",
            message=f"Confirm that you have received ₹{app_row['payment']:.0f} from {app_row['employer_name']}?",
            confirm_text="Yes, Payment Received",
            is_danger=False,
            on_confirm=do_confirm,
        )

    # ==========================================================================
    # TAB 3: ACCOUNT STANDING & REVIEWS
    # ==========================================================================
    def _build_disputes_tab(self) -> None:
        tab = self.tab_disputes

        self.disputes_scroll = ctk.CTkScrollableFrame(
            tab,
            fg_color="transparent",
            scrollbar_button_color="#1e293b",
            scrollbar_button_hover_color="#334155",
        )
        self.disputes_scroll.pack(fill="both", expand=True, padx=4, pady=4)

        self.refresh_disputes_tab()

    def refresh_disputes_tab(self) -> None:
        """Refreshes worker rating, strikes summary, and employer reviews."""
        for widget in self.disputes_scroll.winfo_children():
            widget.destroy()

        user = self.app.session.current_user
        if not user:
            return

        worker_id = user["user_id"]

        # Fetch strikes and rating metrics for this worker
        strikes = database.get_worker_strikes(worker_id)
        active_strikes = [s for s in strikes if s["is_active"] == 1]
        active_count = len(active_strikes)
        rating_data = database.get_worker_rating(worker_id)

        # ======================================================================
        # KPI METRIC CARDS RIBBON
        # ======================================================================
        kpi_row = ctk.CTkFrame(self.disputes_scroll, fg_color="transparent")
        kpi_row.pack(fill="x", padx=6, pady=(6, 12))

        # KPI 1: Rating Summary Card
        card_rate = ctk.CTkFrame(
            kpi_row,
            fg_color=COLOR_CARD_ALT,
            corner_radius=12,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        card_rate.pack(side="left", fill="both", expand=True, padx=(0, 6))

        cr_inner = ctk.CTkFrame(card_rate, fg_color="transparent")
        cr_inner.pack(padx=16, pady=14)

        ctk.CTkLabel(cr_inner, text="COMMUNITY RATING", font=FONT_BADGE, text_color=COLOR_MUTED_TEXT).pack(anchor="w")
        if rating_data.review_count > 0 and rating_data.avg_rating is not None:
            r_str = f"★ {rating_data.avg_rating:.1f}"
            r_sub = f"Based on {rating_data.review_count} verified {'review' if rating_data.review_count == 1 else 'reviews'}"
            r_col = "#fbbf24"
        else:
            r_str = "★ New"
            r_sub = "No reviews received yet"
            r_col = "#38bdf8"

        ctk.CTkLabel(cr_inner, text=r_str, font=("Segoe UI", 26, "bold"), text_color=r_col).pack(anchor="w", pady=(2, 0))
        ctk.CTkLabel(cr_inner, text=r_sub, font=FONT_SMALL, text_color=COLOR_MUTED_TEXT).pack(anchor="w")

        # KPI 2: Strikes Status Card
        card_strike = ctk.CTkFrame(
            kpi_row,
            fg_color=COLOR_CARD_ALT,
            corner_radius=12,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        card_strike.pack(side="left", fill="both", expand=True, padx=6)

        cs_inner = ctk.CTkFrame(card_strike, fg_color="transparent")
        cs_inner.pack(padx=16, pady=14)

        ctk.CTkLabel(cs_inner, text="ATTENDANCE STRIKES", font=FONT_BADGE, text_color=COLOR_MUTED_TEXT).pack(anchor="w")
        s_col = COLOR_SUCCESS if active_count == 0 else (COLOR_WARNING if active_count < 3 else COLOR_DANGER)
        ctk.CTkLabel(cs_inner, text=f"{active_count} / 3 Strikes", font=("Segoe UI", 26, "bold"), text_color=s_col).pack(anchor="w", pady=(2, 0))
        ctk.CTkLabel(cs_inner, text="3 strikes result in automatic suspension", font=FONT_SMALL, text_color=COLOR_MUTED_TEXT).pack(anchor="w")

        # KPI 3: Account Standing Card
        card_stand = ctk.CTkFrame(
            kpi_row,
            fg_color=COLOR_CARD_ALT,
            corner_radius=12,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        card_stand.pack(side="left", fill="both", expand=True, padx=(6, 0))

        cst_inner = ctk.CTkFrame(card_stand, fg_color="transparent")
        cst_inner.pack(padx=16, pady=14)

        ctk.CTkLabel(cst_inner, text="ACCOUNT STATUS", font=FONT_BADGE, text_color=COLOR_MUTED_TEXT).pack(anchor="w")
        is_susp = user.get("is_suspended", 0) == 1
        st_txt = "SUSPENDED" if is_susp else "IN GOOD STANDING"
        st_col = COLOR_DANGER if is_susp else COLOR_SUCCESS
        ctk.CTkLabel(cst_inner, text=st_txt, font=("Segoe UI", 20, "bold"), text_color=st_col).pack(anchor="w", pady=(4, 0))
        ctk.CTkLabel(cst_inner, text="Verified bilateral protections active", font=FONT_SMALL, text_color=COLOR_MUTED_TEXT).pack(anchor="w")

        # Saved Location & Precision Summary Card
        loc_card = ctk.CTkFrame(
            self.disputes_scroll,
            fg_color=COLOR_CARD_ALT,
            corner_radius=12,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        loc_card.pack(fill="x", padx=6, pady=(0, 12))

        loc_inner = ctk.CTkFrame(loc_card, fg_color="transparent")
        loc_inner.pack(fill="x", padx=16, pady=12)

        loc_left = ctk.CTkFrame(loc_inner, fg_color="transparent")
        loc_left.pack(side="left", fill="x", expand=True)

        acc_val = user.get("location_accuracy", "approximate")
        ctk.CTkLabel(
            loc_left,
            text=f"📍 Saved Location: {user.get('locality', 'Kerala')}  •  Precision: {format_accuracy_label(acc_val)}",
            font=FONT_BODY_BOLD,
            text_color=COLOR_TITLE_TEXT,
        ).pack(anchor="w")

        w_lat = user.get("latitude")
        w_lon = user.get("longitude")
        coord_txt = (
            f"Coordinates: {w_lat:.4f}, {w_lon:.4f} (kept private from employers)"
            if w_lat is not None and w_lon is not None
            else "Coordinates: Using locality preset"
        )
        ctk.CTkLabel(loc_left, text=coord_txt, font=FONT_SMALL, text_color=COLOR_MUTED_TEXT).pack(anchor="w", pady=(2, 0))

        ctk.CTkButton(
            loc_inner,
            text="Update Location",
            width=130,
            height=34,
            font=FONT_SMALL_BOLD,
            fg_color=COLOR_PRIMARY,
            hover_color=COLOR_PRIMARY_HOVER,
            corner_radius=8,
            command=self._open_location_modal,
        ).pack(side="right")

        # Strikes List
        if active_strikes:
            ctk.CTkLabel(self.disputes_scroll, text="Active Strikes on Record:", font=FONT_BODY_BOLD, text_color=COLOR_DANGER).pack(anchor="w", padx=10, pady=(10, 4))
            for st in active_strikes:
                s_card = ctk.CTkFrame(self.disputes_scroll, fg_color=COLOR_CARD_ALT, corner_radius=10, border_width=1, border_color=COLOR_DANGER)
                s_card.pack(fill="x", padx=6, pady=4)
                s_box = ctk.CTkFrame(s_card, fg_color="transparent")
                s_box.pack(fill="x", padx=14, pady=10)
                ctk.CTkLabel(s_box, text=f"Strike #{st['strike_id']} — Job: {st['job_title']}", font=FONT_BODY_BOLD, text_color=COLOR_DANGER).pack(anchor="w")
                ctk.CTkLabel(s_box, text=f"Reason: {st['reason']}  •  Issued: {st['issued_at']}", font=FONT_SMALL, text_color=COLOR_MUTED_TEXT).pack(anchor="w")

        # ======================================================================
        # EMPLOYER REVIEWS & RATINGS RECEIVED
        # ======================================================================
        reviews = database.get_worker_reviews(worker_id)
        ctk.CTkLabel(
            self.disputes_scroll,
            text=f"Employer Feedback & Reviews ({len(reviews)}):",
            font=FONT_SECTION,
            text_color=COLOR_TITLE_TEXT,
        ).pack(anchor="w", padx=10, pady=(16, 6))

        if not reviews:
            self.create_empty_state(
                self.disputes_scroll,
                title="No Reviews Received Yet",
                subtitle="Complete accepted shifts to earn 5-star ratings and community feedback from local employers.",
                icon="⭐",
            )
        else:
            for r in reviews:
                r_card = ctk.CTkFrame(
                    self.disputes_scroll,
                    fg_color=COLOR_CARD_ALT,
                    corner_radius=10,
                    border_width=1,
                    border_color=COLOR_BORDER,
                )
                r_card.pack(fill="x", padx=6, pady=4)

                r_box = ctk.CTkFrame(r_card, fg_color="transparent")
                r_box.pack(fill="x", padx=14, pady=12)

                top_r = ctk.CTkFrame(r_box, fg_color="transparent")
                top_r.pack(fill="x")

                star_stars = "★" * r["rating"] + "☆" * (5 - r["rating"])
                ctk.CTkLabel(top_r, text=f"{star_stars} ({r['rating']}/5)", font=FONT_BODY_BOLD, text_color="#fbbf24").pack(side="left")
                ctk.CTkLabel(top_r, text=f"Employer: {r['employer_name']}", font=FONT_SMALL_BOLD, text_color=COLOR_TITLE_TEXT).pack(side="left", padx=(12, 0))
                ctk.CTkLabel(top_r, text=f"{r['created_at']}", font=FONT_SMALL, text_color=COLOR_MUTED_TEXT).pack(side="right")

                job_info = f"Shift: {r['job_title']}"
                if r.get("comment"):
                    job_info += f"  •  \"{r['comment']}\""
                ctk.CTkLabel(r_box, text=job_info, font=FONT_SMALL, text_color=COLOR_BODY_TEXT, wraplength=700, justify="left").pack(anchor="w", pady=(6, 0))

        # ======================================================================
        # WAGE-THEFT DISPUTES SECTION
        # ======================================================================
        complaints = database.get_complaints_by_user(worker_id, as_complainant=True)

        ctk.CTkLabel(
            self.disputes_scroll,
            text=f"Wage Disputes Lodged by You ({len(complaints)}):",
            font=FONT_SECTION,
            text_color=COLOR_TITLE_TEXT,
        ).pack(anchor="w", padx=10, pady=(20, 6))

        if not complaints:
            self.create_empty_state(
                self.disputes_scroll,
                title="No Wage Disputes Reported",
                subtitle="You have zero wage disputes on record. If an employer withholds pay, you can lodge a dispute from 'My Applications'.",
                icon="🛡️",
            )
        else:
            for c in complaints:
                self._render_complaint_card(c)

    def _render_complaint_card(self, c: Dict[str, Any]) -> None:
        card = ctk.CTkFrame(
            self.disputes_scroll,
            fg_color=COLOR_CARD_ALT,
            corner_radius=10,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        card.pack(fill="x", padx=6, pady=4)

        box = ctk.CTkFrame(card, fg_color="transparent")
        box.pack(fill="both", expand=True, padx=14, pady=12)

        top = ctk.CTkFrame(box, fg_color="transparent")
        top.pack(fill="x")

        ctk.CTkLabel(top, text=f"Complaint #{c['complaint_id']} — {c['job_title']}", font=FONT_BODY_BOLD, text_color=COLOR_TITLE_TEXT).pack(side="left")

        status_colors = {
            "submitted": COLOR_WARNING,
            "under_review": "#0284c7",
            "verified": COLOR_SUCCESS,
            "dismissed": COLOR_MUTED_TEXT[1],
        }
        status_lbl = ctk.CTkLabel(
            top,
            text=f" {c['status'].upper()} ",
            font=FONT_BADGE,
            fg_color=status_colors.get(c["status"], COLOR_SECONDARY),
            text_color="#ffffff",
            corner_radius=6,
        )
        status_lbl.pack(side="right")

        ctk.CTkLabel(
            box,
            text=f"Employer: {c['other_party_name']}  |  Agreed Pay: ₹{c['agreed_payment']:.0f}  |  Submitted: {c['created_at']}",
            font=FONT_SMALL,
            text_color=COLOR_MUTED_TEXT,
        ).pack(anchor="w", pady=(4, 2))

        ctk.CTkLabel(
            box,
            text=f"Details: {c['details']}",
            font=FONT_SMALL,
            text_color=COLOR_BODY_TEXT,
            wraplength=700,
            justify="left",
        ).pack(anchor="w")

        if c.get("admin_notes"):
            ctk.CTkLabel(
                box,
                text=f"Admin Resolution Note: {c['admin_notes']}",
                font=FONT_SMALL_BOLD,
                text_color=COLOR_PRIMARY,
            ).pack(anchor="w", pady=(4, 0))

    # ==========================================================================
    # MODAL: REPORT NON-PAYMENT
    # ==========================================================================
    def _open_dispute_modal(self, app_row: Dict[str, Any]) -> None:
        """Opens modal dialog for reporting wage non-payment."""
        modal = self.show_modal(title="Report Wage Non-Payment", width=500, height=460)

        card = ctk.CTkFrame(modal, fg_color=COLOR_CARD, corner_radius=14, border_width=1, border_color=COLOR_BORDER)
        card.pack(fill="both", expand=True, padx=16, pady=16)

        # Bottom buttons pinned
        btn_box = ctk.CTkFrame(card, fg_color="transparent")
        btn_box.pack(side="bottom", fill="x", pady=(12, 0))

        content = ctk.CTkFrame(card, fg_color="transparent")
        content.pack(side="top", fill="both", expand=True)

        ctk.CTkLabel(content, text="Lodge Wage-Theft Complaint", font=FONT_SECTION, text_color=COLOR_TITLE_TEXT).pack(anchor="w", pady=(2, 2))
        ctk.CTkLabel(
            content,
            text="Admins will investigate. Verified non-payment blacklists the employer.",
            font=FONT_SMALL,
            text_color=COLOR_MUTED_TEXT,
        ).pack(anchor="w", pady=(0, 12))

        # Job Summary info
        info_frame = ctk.CTkFrame(content, fg_color=COLOR_CARD_ALT, corner_radius=8, border_width=1, border_color=COLOR_BORDER)
        info_frame.pack(fill="x", pady=(0, 10))

        in_box = ctk.CTkFrame(info_frame, fg_color="transparent")
        in_box.pack(fill="x", padx=12, pady=10)

        ctk.CTkLabel(in_box, text=f"Job: {app_row['job_title']}", font=FONT_BODY_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w")
        ctk.CTkLabel(in_box, text=f"Employer: {app_row['employer_name']}", font=FONT_SMALL, text_color=COLOR_MUTED_TEXT).pack(anchor="w")
        ctk.CTkLabel(
            in_box,
            text=f"Agreed Shift Pay: ₹{app_row['payment']:.0f}",
            font=FONT_BODY_BOLD,
            text_color=COLOR_SUCCESS,
        ).pack(anchor="w", pady=(2, 0))

        ctk.CTkLabel(content, text="Incident Statement", font=FONT_BODY_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w", pady=(6, 2))
        details_box = ctk.CTkTextbox(
            content,
            height=100,
            font=FONT_BODY,
            fg_color=COLOR_INPUT_BG,
            border_color="#334155",
            border_width=1,
            corner_radius=8,
        )
        details_box.pack(fill="x", pady=(0, 8))
        details_box.insert("1.0", "Completed shift on scheduled date but employer refused payment without cause.")

        def submit_complaint() -> None:
            details_text = details_box.get("1.0", "end").strip()
            if not details_text:
                self.show_alert("Error", "Please provide details of the non-payment.", is_error=True)
                return

            user = self.app.session.current_user
            if not user:
                return

            try:
                database.file_complaint(
                    complaint_type="non_payment",
                    job_id=app_row["job_id"],
                    complainant_id=user["user_id"],
                    accused_id=app_row["employer_id"],
                    details=details_text,
                    agreed_payment=float(app_row["payment"]),
                )
                modal.destroy()
                self.show_alert(
                    title="Complaint Submitted",
                    message="Your wage-theft complaint has been lodged and sent to the administrator queue.",
                )
                self.refresh_disputes_tab()
                self.tabview.set("  Account Standing & Reviews  ")
            except ValueError as e:
                self.show_alert("Submission Failed", str(e), is_error=True)

        ctk.CTkButton(
            btn_box,
            text="Cancel",
            font=FONT_BODY_BOLD,
            height=38,
            fg_color=COLOR_BTN_SECONDARY_BG,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            corner_radius=8,
            command=modal.destroy,
        ).pack(side="left", expand=True, fill="x", padx=(0, 6))

        ctk.CTkButton(
            btn_box,
            text="Submit Dispute",
            font=FONT_BODY_BOLD,
            height=38,
            fg_color=COLOR_DANGER,
            hover_color=COLOR_DANGER_HOVER,
            corner_radius=8,
            command=submit_complaint,
        ).pack(side="right", expand=True, fill="x", padx=(6, 0))

    # ==========================================================================
    # MODAL: UPDATE WORKER LOCATION (PRECISE COORDINATES & OSM LOOKUP)
    # ==========================================================================
    def _open_location_modal(self) -> None:
        """Allows the worker to refine their location via Kerala presets, OSM search, or coordinates."""
        user = self.app.session.current_user
        if not user:
            return

        modal = self.show_modal(title="Update My Location", width=520, height=470)

        card = ctk.CTkFrame(modal, fg_color=COLOR_CARD, corner_radius=14, border_width=1, border_color=COLOR_BORDER)
        card.pack(fill="both", expand=True, padx=16, pady=16)

        btn_box = ctk.CTkFrame(card, fg_color="transparent")
        btn_box.pack(side="bottom", fill="x", padx=16, pady=(8, 14))

        content = ctk.CTkFrame(card, fg_color="transparent")
        content.pack(side="top", fill="both", expand=True, padx=16, pady=(14, 0))

        ctk.CTkLabel(content, text="Set Precise Location", font=FONT_SECTION, text_color=COLOR_TITLE_TEXT).pack(anchor="w")
        cur_acc = user.get("location_accuracy", "approximate")
        ctk.CTkLabel(
            content,
            text=f"Current: {user.get('locality', 'Kerala')} ({format_accuracy_label(cur_acc)})",
            font=FONT_SMALL,
            text_color=COLOR_MUTED_TEXT,
        ).pack(anchor="w", pady=(2, 10))

        accuracy_state = {"value": cur_acc}

        # District & Locality Row
        geo_row = ctk.CTkFrame(content, fg_color="transparent")
        geo_row.pack(fill="x", pady=(0, 10))

        d_col = ctk.CTkFrame(geo_row, fg_color="transparent")
        d_col.pack(side="left", fill="x", expand=True, padx=(0, 6))
        ctk.CTkLabel(d_col, text="District", font=FONT_SMALL_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w")

        cur_dist = user.get("district") if user.get("district") in DISTRICTS else DISTRICTS[0]
        dist_menu = ctk.CTkOptionMenu(
            d_col,
            values=DISTRICTS,
            height=36,
            font=FONT_SMALL,
            fg_color=COLOR_INPUT_BG,
            button_color=COLOR_PRIMARY,
            corner_radius=8,
        )
        dist_menu.pack(fill="x")
        dist_menu.set(cur_dist)

        l_col = ctk.CTkFrame(geo_row, fg_color="transparent")
        l_col.pack(side="left", fill="x", expand=True, padx=(6, 0))
        ctk.CTkLabel(l_col, text="Preset Locality", font=FONT_SMALL_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w")

        init_locs = LOCALITIES_BY_DISTRICT.get(cur_dist, [])
        loc_menu = ctk.CTkOptionMenu(
            l_col,
            values=init_locs,
            height=36,
            font=FONT_SMALL,
            fg_color=COLOR_INPUT_BG,
            button_color=COLOR_PRIMARY,
            corner_radius=8,
        )
        loc_menu.pack(fill="x")
        if user.get("locality") in init_locs:
            loc_menu.set(user["locality"])
        elif init_locs:
            loc_menu.set(init_locs[0])

        # Custom Label + OSM Lookup
        ctk.CTkLabel(content, text="Precise Location / Area Name", font=FONT_SMALL_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w", pady=(4, 2))
        search_row = ctk.CTkFrame(content, fg_color="transparent")
        search_row.pack(fill="x", pady=(0, 10))

        place_entry = ctk.CTkEntry(
            search_row,
            placeholder_text="e.g. Technopark Phase 1, Kazhakkoottam",
            height=36,
            font=FONT_BODY,
            fg_color=COLOR_INPUT_BG,
            border_color="#334155",
            border_width=1,
            corner_radius=8,
        )
        place_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        place_entry.insert(0, user.get("locality", ""))

        # Lat / Lon Row
        coord_row = ctk.CTkFrame(content, fg_color="transparent")
        coord_row.pack(fill="x", pady=(0, 6))

        lat_col = ctk.CTkFrame(coord_row, fg_color="transparent")
        lat_col.pack(side="left", fill="x", expand=True, padx=(0, 6))
        ctk.CTkLabel(lat_col, text="Latitude", font=FONT_SMALL_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w")
        lat_entry = ctk.CTkEntry(
            lat_col,
            height=36,
            font=FONT_BODY,
            fg_color=COLOR_INPUT_BG,
            border_color="#334155",
            border_width=1,
            corner_radius=8,
        )
        lat_entry.pack(fill="x")

        lon_col = ctk.CTkFrame(coord_row, fg_color="transparent")
        lon_col.pack(side="left", fill="x", expand=True, padx=(6, 0))
        ctk.CTkLabel(lon_col, text="Longitude", font=FONT_SMALL_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w")
        lon_entry = ctk.CTkEntry(
            lon_col,
            height=36,
            font=FONT_BODY,
            fg_color=COLOR_INPUT_BG,
            border_color="#334155",
            border_width=1,
            corner_radius=8,
        )
        lon_entry.pack(fill="x")

        status_lbl = ctk.CTkLabel(content, text="", font=FONT_SMALL, text_color=COLOR_MUTED_TEXT)
        status_lbl.pack(anchor="w", pady=(4, 0))

        def fill_coords(lat: Optional[float], lon: Optional[float]) -> None:
            lat_entry.delete(0, "end")
            lon_entry.delete(0, "end")
            if lat is not None and lon is not None:
                lat_entry.insert(0, f"{lat:.6f}")
                lon_entry.insert(0, f"{lon:.6f}")

        init_coords = resolve_coordinates(user.get("locality"), user.get("latitude"), user.get("longitude"))
        if init_coords:
            fill_coords(*init_coords)

        def on_loc_pick(selected_loc: str) -> None:
            place_entry.delete(0, "end")
            place_entry.insert(0, selected_loc)
            coords = resolve_coordinates(selected_loc)
            if coords:
                fill_coords(*coords)
                accuracy_state["value"] = "approximate"

        def on_dist_pick(selected_dist: str) -> None:
            locs = LOCALITIES_BY_DISTRICT.get(selected_dist, [])
            loc_menu.configure(values=locs)
            if locs:
                loc_menu.set(locs[0])
                on_loc_pick(locs[0])

        dist_menu.configure(command=on_dist_pick)
        loc_menu.configure(command=on_loc_pick)

        def do_osm_lookup() -> None:
            q = place_entry.get().strip()
            if not q:
                status_lbl.configure(text="Enter a place name to search on OpenStreetMap.", text_color=COLOR_WARNING)
                return
            status_lbl.configure(text="Searching OpenStreetMap...", text_color=COLOR_MUTED_TEXT)
            d_hint = dist_menu.get()

            def worker() -> None:
                try:
                    res = search_osm_location(q, district_hint=d_hint)
                    err = ""
                except Exception as exc:
                    res = None
                    err = str(exc)

                def done() -> None:
                    if not modal.winfo_exists():
                        return
                    if res:
                        if res["district"] in DISTRICTS:
                            dist_menu.set(res["district"])
                        place_entry.delete(0, "end")
                        place_entry.insert(0, res["label"])
                        fill_coords(res["latitude"], res["longitude"])
                        accuracy_state["value"] = "address"
                        status_lbl.configure(
                            text=f"Found: {res['label']} — click 'Review & Confirm on Map' to verify.",
                            text_color=COLOR_SUCCESS,
                        )
                    elif err:
                        status_lbl.configure(text=f"OSM lookup failed: {err}", text_color=COLOR_WARNING)
                    else:
                        status_lbl.configure(
                            text="No unambiguous Kerala match found. Refine your search or choose a preset.",
                            text_color=COLOR_WARNING,
                        )

                if modal.winfo_exists():
                    modal.after(0, done)

            threading.Thread(target=worker, daemon=True).start()

        ctk.CTkButton(
            search_row,
            text="🔍 Lookup OSM",
            width=120,
            height=36,
            font=FONT_SMALL_BOLD,
            fg_color=COLOR_BTN_SECONDARY_BG,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            corner_radius=8,
            command=do_osm_lookup,
        ).pack(side="right")

        def open_confirmation_map() -> None:
            dist_val = dist_menu.get().strip()
            loc_val = place_entry.get().strip() or loc_menu.get().strip()
            if not loc_val:
                self.show_alert("Validation Error", "Please enter or select a location name.", is_error=True)
                return

            try:
                lat_val, lon_val = validate_kerala_coordinates(lat_entry.get(), lon_entry.get())
            except ValueError as e:
                self.show_alert("Invalid Coordinates", str(e), is_error=True)
                return

            def on_confirmed(c_label: str, final_lat: float, final_lon: float, final_acc: str) -> None:
                try:
                    database.update_user_location(
                        user_id=user["user_id"],
                        district=dist_val,
                        locality=c_label,
                        latitude=final_lat,
                        longitude=final_lon,
                        location_accuracy=final_acc,
                    )
                    self.app.session.refresh()
                    if modal.winfo_exists():
                        modal.destroy()
                    self.refresh_job_feed()
                    self.refresh_applications()
                    self.refresh_disputes_tab()
                    self.show_alert(
                        "Location Confirmed",
                        f"Saved '{c_label}' ({final_lat:.4f}, {final_lon:.4f}) [{format_accuracy_label(final_acc)}].",
                    )
                except ValueError as e:
                    self.show_alert("Update Failed", str(e), is_error=True)

            self.show_location_picker_modal(
                location_label=loc_val,
                latitude=lat_val,
                longitude=lon_val,
                accuracy=accuracy_state["value"],
                marker_color="blue",
                title="Confirm & Adjust Worker Location",
                on_confirm=on_confirmed,
            )

        ctk.CTkButton(
            btn_box,
            text="Cancel",
            font=FONT_BODY_BOLD,
            height=38,
            fg_color=COLOR_BTN_SECONDARY_BG,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            corner_radius=8,
            command=modal.destroy,
        ).pack(side="left", expand=True, fill="x", padx=(0, 6))

        ctk.CTkButton(
            btn_box,
            text="Review & Confirm on Map",
            font=FONT_BODY_BOLD,
            height=38,
            fg_color=COLOR_PRIMARY,
            hover_color=COLOR_PRIMARY_HOVER,
            corner_radius=8,
            command=open_confirmation_map,
        ).pack(side="right", expand=True, fill="x", padx=(6, 0))


if __name__ == "__main__":
    from main import main
    main()
