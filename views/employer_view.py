"""
Employer View for Local Hire.
Features Job Posting with backend blacklist validation, listings management,
applicant review with Haversine proximity, candidate decisions, and no-show reporting.
"""

import os
import sys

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
    JOB_CATEGORIES,
    calculate_distance,
    format_distance,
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
    COLOR_SECONDARY,
    COLOR_SECONDARY_HOVER,
    FONT_TITLE,
    FONT_SECTION,
    FONT_CARD_TITLE,
    FONT_BODY,
    FONT_BODY_BOLD,
    FONT_SMALL,
    FONT_SMALL_BOLD,
    FONT_BADGE,
)


class EmployerView(BaseView):
    """Dashboard interface for Employers and Business Owners."""

    def __init__(self, master: Any, app: Any, **kwargs: Any) -> None:
        super().__init__(master, app, **kwargs)
        self.pack(fill="both", expand=True)

        self._build_ui()

    def _build_ui(self) -> None:
        """Constructs header, alert banners, and navigation tabs."""
        self.create_header(
            title="Employer Console",
            subtitle="Post shifts, evaluate candidate proximity, and manage workforce attendance.",
        )

        user = self.app.session.current_user
        if not user:
            return

        # Blacklist Alert Banner if employer is blacklisted
        if user.get("is_blacklisted", 0) == 1:
            bl_frame = ctk.CTkFrame(
                self,
                fg_color="#450a0a",
                border_width=1,
                border_color=COLOR_DANGER,
                corner_radius=10,
            )
            bl_frame.pack(fill="x", padx=20, pady=(0, 10))

            lbl = ctk.CTkLabel(
                bl_frame,
                text="⚠️ ACCOUNT BLACKLISTED: Your account has been permanently blacklisted due to verified "
                     "wage theft or non-payment. Job posting privileges have been revoked.",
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

        self.tab_listings = self.tabview.add("  My Listings & Applicants  ")
        self.tab_post_job = self.tabview.add("  Post New Shift  ")
        self.tab_disputes = self.tabview.add("  No-Show Reports  ")

        self._build_listings_tab()
        self._build_post_job_tab()
        self._build_disputes_tab()

    # ==========================================================================
    # TAB 1: MY LISTINGS & APPLICANTS
    # ==========================================================================
    def _build_listings_tab(self) -> None:
        tab = self.tab_listings

        top_bar = ctk.CTkFrame(tab, fg_color="transparent")
        top_bar.pack(fill="x", padx=8, pady=(6, 10))

        ctk.CTkLabel(
            top_bar,
            text="Manage active shifts, review worker distance & ratings, and confirm payments.",
            font=FONT_BODY,
            text_color=COLOR_MUTED_TEXT,
        ).pack(side="left")

        ctk.CTkButton(
            top_bar,
            text="🔄 Refresh",
            width=90,
            height=32,
            font=FONT_SMALL_BOLD,
            fg_color=COLOR_BTN_SECONDARY_BG,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            corner_radius=8,
            command=self.refresh_listings,
        ).pack(side="right")

        self.listings_scroll = ctk.CTkScrollableFrame(
            tab,
            fg_color="transparent",
            scrollbar_button_color="#1e293b",
            scrollbar_button_hover_color="#334155",
        )
        self.listings_scroll.pack(fill="both", expand=True, padx=2, pady=2)

        self.refresh_listings()

    def refresh_listings(self) -> None:
        """Fetches employer's jobs and renders them with applicants."""
        for widget in self.listings_scroll.winfo_children():
            widget.destroy()

        user = self.app.session.current_user
        if not user:
            return

        jobs = database.get_jobs_by_employer(user["user_id"])

        if not jobs:
            self.create_empty_state(
                self.listings_scroll,
                title="No Shift Listings Yet",
                subtitle="You have not posted any shifts yet. Click on the 'Post New Shift' tab to publish your first micro-job!",
                icon="📢",
            )
            return

        for job in jobs:
            self._render_job_card(job)

    def _render_job_card(self, job: Dict[str, Any]) -> None:
        """Renders an individual employer job listing with collapsible applicants list."""
        card = ctk.CTkFrame(
            self.listings_scroll,
            fg_color=COLOR_CARD_ALT,
            corner_radius=12,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        card.pack(fill="x", padx=6, pady=6)

        content = ctk.CTkFrame(card, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=16, pady=12)

        # Top row: Job title, category badge, and status switcher
        top_row = ctk.CTkFrame(content, fg_color="transparent")
        top_row.pack(fill="x")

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

        # Right Pay Tag
        pay_box = ctk.CTkFrame(top_row, fg_color="#064e3b", corner_radius=8, border_width=1, border_color="#059669")
        pay_box.pack(side="right")

        pay_inner = ctk.CTkFrame(pay_box, fg_color="transparent")
        pay_inner.pack(padx=10, pady=4)

        ctk.CTkLabel(
            pay_inner,
            text=f"₹{job['payment']:.0f}",
            font=("Segoe UI", 15, "bold"),
            text_color="#34d399",
        ).pack(side="left")
        ctk.CTkLabel(pay_inner, text=" / shift", font=FONT_SMALL, text_color="#a7f3d0").pack(side="left", padx=(2, 0))

        # Middle row: Date, Timing, Locality, and Status Switcher
        mid_row = ctk.CTkFrame(content, fg_color="transparent")
        mid_row.pack(fill="x", pady=(8, 8))

        meta_txt = f"📍 {job['locality']}, {job['district']}  •  📅 {job['job_date']} ({job['start_time']} - {job['end_time']})"
        ctk.CTkLabel(mid_row, text=meta_txt, font=FONT_SMALL, text_color=COLOR_MUTED_TEXT).pack(side="left")

        # Job Status Menu (Open / Closed)
        status_frame = ctk.CTkFrame(mid_row, fg_color="transparent")
        status_frame.pack(side="right")

        ctk.CTkLabel(status_frame, text="Status:", font=FONT_SMALL_BOLD, text_color=COLOR_MUTED_TEXT).pack(side="left", padx=(0, 6))

        job_status = job["status"]
        status_menu = ctk.CTkOptionMenu(
            status_frame,
            values=["open", "closed"],
            command=lambda val, jid=job["job_id"]: self._update_job_status(jid, val),
            width=90,
            height=28,
            font=FONT_SMALL,
            fg_color=COLOR_CARD_ALT,
            button_color=COLOR_PRIMARY,
            corner_radius=6,
        )
        status_menu.pack(side="left")
        status_menu.set(job_status)

        # Applicants Section Divider
        div = ctk.CTkFrame(content, height=1, fg_color=COLOR_BORDER)
        div.pack(fill="x", pady=(4, 8))

        # Applicants Count and Header
        applicants = database.get_job_applicants(job["job_id"])
        app_count = len(applicants)

        app_header = ctk.CTkFrame(content, fg_color="transparent")
        app_header.pack(fill="x")

        ctk.CTkLabel(
            app_header,
            text=f"Applicants ({app_count}):",
            font=FONT_BODY_BOLD,
            text_color=COLOR_TITLE_TEXT,
        ).pack(side="left")

        # Container for applicant rows
        app_container = ctk.CTkFrame(content, fg_color="transparent")
        app_container.pack(fill="x", pady=(4, 0))

        if not applicants:
            ctk.CTkLabel(
                app_container,
                text="No applications received yet for this listing.",
                font=FONT_SMALL,
                text_color=COLOR_MUTED_TEXT,
            ).pack(anchor="w", pady=4)
        else:
            for applicant in applicants:
                self._render_applicant_row(app_container, job, applicant)

    def _render_applicant_row(
        self,
        container: ctk.CTkFrame,
        job: Dict[str, Any],
        applicant: Dict[str, Any],
    ) -> None:
        """Renders individual applicant info, proximity distance, strikes, and decision buttons."""
        app_box = ctk.CTkFrame(
            container,
            fg_color=COLOR_CARD_ALT,
            corner_radius=8,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        app_box.pack(fill="x", pady=4)

        inner = ctk.CTkFrame(app_box, fg_color="transparent")
        inner.pack(fill="x", padx=14, pady=10)

        # Worker Details (Name, Rating Badge, Phone, Locality, Distance)
        left = ctk.CTkFrame(inner, fg_color="transparent")
        left.pack(side="left")

        # Top line: Name + Rating Badge
        name_line = ctk.CTkFrame(left, fg_color="transparent")
        name_line.pack(anchor="w")

        name_txt = f"{applicant['worker_name']} (📞 {applicant['worker_phone']})"
        ctk.CTkLabel(name_line, text=name_txt, font=FONT_BODY_BOLD, text_color=COLOR_TITLE_TEXT).pack(side="left")

        # Rating Badge (e.g. '★ 4.8 (5 reviews)' or '★ New Worker')
        avg_rating = applicant.get("avg_rating")
        review_count = applicant.get("review_count", 0)
        if review_count and review_count > 0 and avg_rating is not None:
            rating_text = f"★ {avg_rating:.1f} ({review_count} {'review' if review_count == 1 else 'reviews'})"
            rating_bg = "#854d0e"  # Dark amber
            rating_fg = "#fef08a"  # Light yellow
        else:
            rating_text = "★ New Worker"
            rating_bg = "#0369a1"  # Ocean blue
            rating_fg = "#e0f2fe"

        rating_badge = ctk.CTkLabel(
            name_line,
            text=f" {rating_text} ",
            font=FONT_BADGE,
            fg_color=rating_bg,
            text_color=rating_fg,
            corner_radius=6,
        )
        rating_badge.pack(side="left", padx=(8, 0))

        # Calculate distance between worker locality and job locality
        dist_km = calculate_distance(applicant["worker_locality"], job["locality"])
        dist_display = format_distance(dist_km)

        meta_txt = f"📍 Locality: {applicant['worker_locality']}  •  Proximity: {dist_display}"
        ctk.CTkLabel(left, text=meta_txt, font=FONT_SMALL, text_color=COLOR_MUTED_TEXT).pack(anchor="w", pady=(2, 0))

        # Strikes indicator
        strikes_count = applicant.get("active_strikes_count", 0)
        if strikes_count > 0:
            strike_color = COLOR_DANGER if strikes_count >= 3 else COLOR_WARNING
            ctk.CTkLabel(
                left,
                text=f"⚠️ {strikes_count} Active Strike(s) on record",
                font=FONT_SMALL_BOLD,
                text_color=strike_color,
            ).pack(anchor="w", pady=(2, 0))

        # Action Buttons on Right
        right = ctk.CTkFrame(inner, fg_color="transparent")
        right.pack(side="right")

        app_status = applicant["status"]
        app_id = applicant["application_id"]

        if app_status == "applied":
            # Accept Button
            ctk.CTkButton(
                right,
                text="✓ Accept",
                font=FONT_SMALL_BOLD,
                width=80,
                height=30,
                fg_color=COLOR_SUCCESS,
                hover_color=COLOR_SUCCESS_HOVER,
                corner_radius=6,
                command=lambda: self._handle_applicant_decision(app_id, "accepted"),
            ).pack(side="left", padx=4)

            # Reject Button
            ctk.CTkButton(
                right,
                text="✕ Reject",
                font=FONT_SMALL_BOLD,
                width=80,
                height=30,
                fg_color=COLOR_DANGER,
                hover_color=COLOR_DANGER_HOVER,
                corner_radius=6,
                command=lambda: self._handle_applicant_decision(app_id, "rejected"),
            ).pack(side="left", padx=4)

        elif app_status == "accepted":
            ctk.CTkLabel(
                right,
                text=" ACCEPTED ",
                font=FONT_BADGE,
                fg_color=COLOR_SUCCESS,
                text_color="#ffffff",
                corner_radius=6,
            ).pack(side="left", padx=6)

            # Mark Completed & Review button
            ctk.CTkButton(
                right,
                text="✓ Mark Completed & Review",
                font=FONT_SMALL_BOLD,
                width=180,
                height=30,
                fg_color=COLOR_SUCCESS,
                hover_color=COLOR_SUCCESS_HOVER,
                corner_radius=6,
                command=lambda: self._open_review_modal(job, applicant),
            ).pack(side="left", padx=4)

            # Report No-Show button
            ctk.CTkButton(
                right,
                text="Report No-Show",
                font=FONT_SMALL_BOLD,
                width=115,
                height=30,
                fg_color=COLOR_DANGER,
                hover_color=COLOR_DANGER_HOVER,
                corner_radius=6,
                command=lambda: self._open_no_show_modal(job, applicant),
            ).pack(side="left", padx=4)

        elif app_status == "completed":
            ctk.CTkLabel(
                right,
                text=" COMPLETED & PAID ",
                font=FONT_BADGE,
                fg_color="#7c3aed",
                text_color="#ffffff",
                corner_radius=6,
            ).pack(side="left", padx=6)

        else:
            ctk.CTkLabel(
                right,
                text=f" {app_status.upper()} ",
                font=FONT_BADGE,
                fg_color=COLOR_SECONDARY,
                text_color="#ffffff",
                corner_radius=6,
            ).pack(side="left", padx=6)

    def _handle_applicant_decision(self, app_id: int, decision: str) -> None:
        user = self.app.session.current_user
        if not user:
            return

        try:
            database.update_application_status(
                application_id=app_id,
                new_status=decision,
                employer_id=user["user_id"],
            )
            self.refresh_listings()
        except ValueError as e:
            self.show_alert("Action Failed", str(e), is_error=True)

    def _update_job_status(self, job_id: int, new_status: str) -> None:
        user = self.app.session.current_user
        if not user:
            return

        try:
            database.update_job_status(job_id=job_id, new_status=new_status, employer_id=user["user_id"])
            self.refresh_listings()
        except ValueError as e:
            self.show_alert("Status Update Failed", str(e), is_error=True)

    # ==========================================================================
    # TAB 2: POST NEW JOB
    # ==========================================================================
    def _build_post_job_tab(self) -> None:
        tab = self.tab_post_job

        card = ctk.CTkFrame(
            tab,
            fg_color=COLOR_CARD_ALT,
            corner_radius=12,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        card.pack(fill="x", padx=16, pady=12)

        content = ctk.CTkFrame(card, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=24, pady=18)

        ctk.CTkLabel(content, text="Create a Micro-Job Shift", font=FONT_SECTION, text_color=COLOR_TITLE_TEXT).pack(anchor="w")
        ctk.CTkLabel(
            content,
            text="Specify shift timing, guaranteed compensation, and exact Kerala locality.",
            font=FONT_SMALL,
            text_color=COLOR_MUTED_TEXT,
        ).pack(anchor="w", pady=(0, 16))

        # Job Title
        ctk.CTkLabel(content, text="Shift Title", font=FONT_BODY_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w", pady=(4, 2))
        self.job_title_entry = ctk.CTkEntry(
            content,
            placeholder_text="e.g. Sales Assistant or Event Setup Helper",
            height=38,
            font=FONT_BODY,
            fg_color=COLOR_INPUT_BG,
            border_color="#334155",
            border_width=1,
            corner_radius=8,
        )
        self.job_title_entry.pack(fill="x", pady=(0, 12))

        # Category and Payment Row
        row1 = ctk.CTkFrame(content, fg_color="transparent")
        row1.pack(fill="x", pady=(0, 12))

        # Category
        cat_box = ctk.CTkFrame(row1, fg_color="transparent")
        cat_box.pack(side="left", fill="x", expand=True, padx=(0, 8))
        ctk.CTkLabel(cat_box, text="Category", font=FONT_BODY_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w", pady=(0, 2))
        self.job_category_menu = ctk.CTkOptionMenu(
            cat_box,
            values=JOB_CATEGORIES,
            height=38,
            font=FONT_BODY,
            fg_color=COLOR_INPUT_BG,
            button_color=COLOR_PRIMARY,
            button_hover_color=COLOR_PRIMARY_HOVER,
            corner_radius=8,
        )
        self.job_category_menu.pack(fill="x")
        self.job_category_menu.set(JOB_CATEGORIES[0])

        # Payment (₹)
        pay_box = ctk.CTkFrame(row1, fg_color="transparent")
        pay_box.pack(side="left", fill="x", expand=True, padx=(8, 0))
        ctk.CTkLabel(pay_box, text="Shift Payment (₹)", font=FONT_BODY_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w", pady=(0, 2))
        self.job_pay_entry = ctk.CTkEntry(
            pay_box,
            placeholder_text="e.g. 800",
            height=38,
            font=FONT_BODY,
            fg_color=COLOR_INPUT_BG,
            border_color="#334155",
            border_width=1,
            corner_radius=8,
        )
        self.job_pay_entry.pack(fill="x")

        # District and Locality Row
        geo_box = ctk.CTkFrame(content, fg_color="transparent")
        geo_box.pack(fill="x", pady=(0, 12))

        # District
        dist_box = ctk.CTkFrame(geo_box, fg_color="transparent")
        dist_box.pack(side="left", fill="x", expand=True, padx=(0, 8))
        ctk.CTkLabel(dist_box, text="District", font=FONT_BODY_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w", pady=(0, 2))
        self.job_district_menu = ctk.CTkOptionMenu(
            dist_box,
            values=DISTRICTS,
            command=self._on_job_district_changed,
            height=38,
            font=FONT_BODY,
            fg_color=COLOR_INPUT_BG,
            button_color=COLOR_PRIMARY,
            button_hover_color=COLOR_PRIMARY_HOVER,
            corner_radius=8,
        )
        self.job_district_menu.pack(fill="x")
        self.job_district_menu.set(DISTRICTS[0])

        # Locality
        loc_box = ctk.CTkFrame(geo_box, fg_color="transparent")
        loc_box.pack(side="left", fill="x", expand=True, padx=(8, 0))
        ctk.CTkLabel(loc_box, text="Locality", font=FONT_BODY_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w", pady=(0, 2))
        initial_locs = LOCALITIES_BY_DISTRICT[DISTRICTS[0]]
        self.job_locality_menu = ctk.CTkOptionMenu(
            loc_box,
            values=initial_locs,
            height=38,
            font=FONT_BODY,
            fg_color=COLOR_INPUT_BG,
            button_color=COLOR_PRIMARY,
            button_hover_color=COLOR_PRIMARY_HOVER,
            corner_radius=8,
        )
        self.job_locality_menu.pack(fill="x")
        self.job_locality_menu.set(initial_locs[0])

        # Date and Timing Row
        time_box = ctk.CTkFrame(content, fg_color="transparent")
        time_box.pack(fill="x", pady=(0, 16))

        # Date
        date_col = ctk.CTkFrame(time_box, fg_color="transparent")
        date_col.pack(side="left", fill="x", expand=True, padx=(0, 8))
        ctk.CTkLabel(date_col, text="Shift Date (YYYY-MM-DD)", font=FONT_BODY_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w", pady=(0, 2))
        self.job_date_entry = ctk.CTkEntry(
            date_col,
            placeholder_text="2026-11-20",
            height=38,
            font=FONT_BODY,
            fg_color=COLOR_INPUT_BG,
            border_color="#334155",
            border_width=1,
            corner_radius=8,
        )
        self.job_date_entry.insert(0, "2026-11-20")
        self.job_date_entry.pack(fill="x")

        # Start Time
        start_col = ctk.CTkFrame(time_box, fg_color="transparent")
        start_col.pack(side="left", fill="x", expand=True, padx=4)
        ctk.CTkLabel(start_col, text="Start Time", font=FONT_BODY_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w", pady=(0, 2))
        self.job_start_entry = ctk.CTkEntry(
            start_col,
            placeholder_text="09:00",
            height=38,
            font=FONT_BODY,
            fg_color=COLOR_INPUT_BG,
            border_color="#334155",
            border_width=1,
            corner_radius=8,
        )
        self.job_start_entry.insert(0, "09:00")
        self.job_start_entry.pack(fill="x")

        # End Time
        end_col = ctk.CTkFrame(time_box, fg_color="transparent")
        end_col.pack(side="left", fill="x", expand=True, padx=(8, 0))
        ctk.CTkLabel(end_col, text="End Time", font=FONT_BODY_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w", pady=(0, 2))
        self.job_end_entry = ctk.CTkEntry(
            end_col,
            placeholder_text="17:00",
            height=38,
            font=FONT_BODY,
            fg_color=COLOR_INPUT_BG,
            border_color="#334155",
            border_width=1,
            corner_radius=8,
        )
        self.job_end_entry.insert(0, "17:00")
        self.job_end_entry.pack(fill="x")

        # Submit Button
        self.btn_submit_job = ctk.CTkButton(
            content,
            text="Publish Shift Listing",
            font=FONT_BODY_BOLD,
            height=44,
            fg_color=COLOR_PRIMARY,
            hover_color=COLOR_PRIMARY_HOVER,
            corner_radius=8,
            command=self._handle_create_job,
        )
        self.btn_submit_job.pack(fill="x", pady=(10, 4))

    def _on_job_district_changed(self, selected_district: str) -> None:
        localities = LOCALITIES_BY_DISTRICT.get(selected_district, [])
        self.job_locality_menu.configure(values=localities)
        if localities:
            self.job_locality_menu.set(localities[0])

    def _handle_create_job(self) -> None:
        """Submits job creation to database layer (strictly validating blacklist)."""
        user = self.app.session.current_user
        if not user:
            return

        title = self.job_title_entry.get().strip()
        category = self.job_category_menu.get().strip()
        district = self.job_district_menu.get().strip()
        locality = self.job_locality_menu.get().strip()
        job_date = self.job_date_entry.get().strip()
        start_time = self.job_start_entry.get().strip()
        end_time = self.job_end_entry.get().strip()
        pay_str = self.job_pay_entry.get().strip()

        if not title:
            self.show_alert("Validation Error", "Job title is required.", is_error=True)
            return

        try:
            payment = float(pay_str)
            if payment <= 0:
                raise ValueError()
        except ValueError:
            self.show_alert("Validation Error", "Payment must be a positive number.", is_error=True)
            return

        try:
            job_id = database.create_job(
                employer_id=user["user_id"],
                title=title,
                category=category,
                district=district,
                locality=locality,
                job_date=job_date,
                start_time=start_time,
                end_time=end_time,
                payment=payment,
            )
            self.show_alert(
                title="Shift Published",
                message=f"'{title}' has been published successfully. Nearby workers can now apply.",
            )
            self.job_title_entry.delete(0, "end")
            self.job_pay_entry.delete(0, "end")
            self.refresh_listings()
            self.tabview.set("  My Listings & Applicants  ")
        except ValueError as e:
            self.show_alert(title="Creation Blocked", message=str(e), is_error=True)
            self.app.session.refresh()

    # ==========================================================================
    # TAB 3: NO-SHOW DISPUTES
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
        """Refreshes employer's complaints lodged against workers."""
        for widget in self.disputes_scroll.winfo_children():
            widget.destroy()

        user = self.app.session.current_user
        if not user:
            return

        complaints = database.get_complaints_by_user(user["user_id"], as_complainant=True)

        ctk.CTkLabel(
            self.disputes_scroll,
            text=f"Worker Attendance & No-Show Complaints ({len(complaints)}):",
            font=FONT_SECTION,
            text_color=COLOR_TITLE_TEXT,
        ).pack(anchor="w", padx=10, pady=(6, 8))

        if not complaints:
            self.create_empty_state(
                self.disputes_scroll,
                title="No Attendance Disputes",
                subtitle="No attendance disputes reported. You can report an accepted worker who failed to show up from 'My Listings'.",
                icon="🛡️",
            )
        else:
            for c in complaints:
                self._render_no_show_complaint_card(c)

    def _render_no_show_complaint_card(self, c: Dict[str, Any]) -> None:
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
            text=f"Worker: {c['other_party_name']} (📞 {c['other_party_phone']})  |  Submitted: {c['created_at']}",
            font=FONT_SMALL,
            text_color=COLOR_MUTED_TEXT,
        ).pack(anchor="w", pady=(4, 2))

        ctk.CTkLabel(box, text=f"Incident: {c['details']}", font=FONT_SMALL, text_color=COLOR_BODY_TEXT, wraplength=700, justify="left").pack(anchor="w")

        if c.get("admin_notes"):
            ctk.CTkLabel(
                box,
                text=f"Admin Resolution Note: {c['admin_notes']}",
                font=FONT_SMALL_BOLD,
                text_color=COLOR_PRIMARY,
            ).pack(anchor="w", pady=(4, 0))

    # ==========================================================================
    # MODAL: REPORT WORKER NO-SHOW
    # ==========================================================================
    def _open_no_show_modal(self, job: Dict[str, Any], applicant: Dict[str, Any]) -> None:
        modal = self.show_modal(title="Report Worker No-Show", width=500, height=440)

        card = ctk.CTkFrame(modal, fg_color=COLOR_CARD, corner_radius=14, border_width=1, border_color=COLOR_BORDER)
        card.pack(fill="both", expand=True, padx=16, pady=16)

        btn_box = ctk.CTkFrame(card, fg_color="transparent")
        btn_box.pack(side="bottom", fill="x", pady=(12, 0))

        content = ctk.CTkFrame(card, fg_color="transparent")
        content.pack(side="top", fill="both", expand=True)

        ctk.CTkLabel(content, text="Lodge No-Show Complaint", font=FONT_SECTION, text_color=COLOR_TITLE_TEXT).pack(anchor="w", pady=(2, 2))
        ctk.CTkLabel(
            content,
            text="Admins will review. Verified complaints issue a strike against the worker.",
            font=FONT_SMALL,
            text_color=COLOR_MUTED_TEXT,
        ).pack(anchor="w", pady=(0, 12))

        info = ctk.CTkFrame(content, fg_color=COLOR_CARD_ALT, corner_radius=8, border_width=1, border_color=COLOR_BORDER)
        info.pack(fill="x", pady=(0, 10))

        in_box = ctk.CTkFrame(info, fg_color="transparent")
        in_box.pack(fill="x", padx=12, pady=10)

        ctk.CTkLabel(in_box, text=f"Job: {job['title']}", font=FONT_BODY_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w")
        ctk.CTkLabel(in_box, text=f"Worker: {applicant['worker_name']} (📞 {applicant['worker_phone']})", font=FONT_SMALL, text_color=COLOR_MUTED_TEXT).pack(anchor="w")

        ctk.CTkLabel(content, text="Incident Details", font=FONT_BODY_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w", pady=(6, 2))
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
        details_box.insert("1.0", "Worker accepted shift but failed to arrive at the designated time without notice.")

        def submit_no_show() -> None:
            details_text = details_box.get("1.0", "end").strip()
            if not details_text:
                self.show_alert("Error", "Please provide details of the no-show incident.", is_error=True)
                return

            user = self.app.session.current_user
            if not user:
                return

            try:
                database.file_complaint(
                    complaint_type="no_show",
                    job_id=job["job_id"],
                    complainant_id=user["user_id"],
                    accused_id=applicant["worker_id"],
                    details=details_text,
                )
                modal.destroy()
                self.show_alert(
                    title="No-Show Reported",
                    message=f"No-show complaint against {applicant['worker_name']} lodged for administrator investigation.",
                )
                self.refresh_disputes_tab()
                self.tabview.set("  No-Show Reports  ")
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
            text="Submit Report",
            font=FONT_BODY_BOLD,
            height=38,
            fg_color=COLOR_DANGER,
            hover_color=COLOR_DANGER_HOVER,
            corner_radius=8,
            command=submit_no_show,
        ).pack(side="right", expand=True, fill="x", padx=(6, 0))

    # ==========================================================================
    # MODAL: REVIEW WORKER & MARK COMPLETED
    # ==========================================================================
    def _open_review_modal(self, job: Dict[str, Any], applicant: Dict[str, Any]) -> None:
        """Opens modal dialog allowing employer to rate worker (1-5 stars) and confirm payment."""
        modal = self.show_modal(title="Worker Performance Review & Completion", width=520, height=560)
        modal.resizable(True, True)

        card = ctk.CTkFrame(modal, fg_color=COLOR_CARD, corner_radius=14, border_width=1, border_color=COLOR_BORDER)
        card.pack(fill="both", expand=True, padx=16, pady=16)

        # Bottom Action Buttons - packed first to guarantee visibility
        btn_box = ctk.CTkFrame(card, fg_color="transparent")
        btn_box.pack(side="bottom", fill="x", pady=(14, 0))

        content = ctk.CTkFrame(card, fg_color="transparent")
        content.pack(side="top", fill="both", expand=True)

        ctk.CTkLabel(
            content,
            text="Rate & Confirm Shift Completion",
            font=FONT_SECTION,
            text_color=COLOR_TITLE_TEXT,
        ).pack(anchor="w", pady=(2, 2))

        ctk.CTkLabel(
            content,
            text="Submitting a rating records worker performance and confirms payment.",
            font=FONT_SMALL,
            text_color=COLOR_MUTED_TEXT,
        ).pack(anchor="w", pady=(0, 12))

        # Job and Worker Summary Box
        summary = ctk.CTkFrame(content, fg_color=COLOR_CARD_ALT, corner_radius=10, border_width=1, border_color=COLOR_BORDER)
        summary.pack(fill="x", pady=(0, 14))

        s_inner = ctk.CTkFrame(summary, fg_color="transparent")
        s_inner.pack(fill="x", padx=14, pady=12)

        ctk.CTkLabel(s_inner, text=f"Shift: {job['title']}", font=FONT_BODY_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w")
        ctk.CTkLabel(
            s_inner,
            text=f"Worker: {applicant['worker_name']} (📞 {applicant['worker_phone']})",
            font=FONT_SMALL,
            text_color=COLOR_TITLE_TEXT,
        ).pack(anchor="w", pady=(2, 0))
        ctk.CTkLabel(
            s_inner,
            text=f"Agreed Shift Pay: ₹{job.get('payment', 0):.0f}  •  Locality: {job.get('locality', '')}",
            font=FONT_SMALL_BOLD,
            text_color=COLOR_SUCCESS,
        ).pack(anchor="w", pady=(2, 0))

        # Rating selection
        ctk.CTkLabel(content, text="Performance Rating (1 to 5 Stars)", font=FONT_BODY_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w", pady=(4, 4))

        rating_descriptions = {
            "★ 5": "★ 5 - Outstanding / Shift Completed Perfectly",
            "★ 4": "★ 4 - Very Good / Highly Reliable & Punctual",
            "★ 3": "★ 3 - Satisfactory / Met Core Requirements",
            "★ 2": "★ 2 - Below Expectations / Minor Issues",
            "★ 1": "★ 1 - Unsatisfactory Work / Significant Problems",
        }

        desc_lbl = ctk.CTkLabel(
            content,
            text=rating_descriptions["★ 5"],
            font=FONT_SMALL_BOLD,
            text_color="#fbbf24",
        )

        def on_rating_changed(choice: str) -> None:
            desc_lbl.configure(text=rating_descriptions.get(choice, ""))

        star_selector = ctk.CTkSegmentedButton(
            content,
            values=["★ 1", "★ 2", "★ 3", "★ 4", "★ 5"],
            font=FONT_BODY_BOLD,
            selected_color=COLOR_PRIMARY,
            selected_hover_color=COLOR_PRIMARY_HOVER,
            unselected_color=COLOR_CARD_ALT,
            unselected_hover_color=COLOR_CARD_HOVER,
            command=on_rating_changed,
            corner_radius=8,
            height=38,
        )
        star_selector.pack(fill="x", pady=(0, 4))
        star_selector.set("★ 5")

        desc_lbl.pack(anchor="w", pady=(0, 12))

        # Optional feedback comment
        ctk.CTkLabel(content, text="Optional Feedback / Comments", font=FONT_BODY_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w", pady=(0, 2))
        comment_box = ctk.CTkTextbox(
            content,
            height=85,
            font=FONT_BODY,
            fg_color=COLOR_INPUT_BG,
            border_color="#334155",
            border_width=1,
            corner_radius=8,
        )
        comment_box.pack(fill="x", pady=(0, 8))

        def submit_review_action() -> None:
            selected_str = star_selector.get()
            try:
                rating_val = int(selected_str.replace("★", "").strip())
            except Exception:
                rating_val = 5

            comment_val = comment_box.get("1.0", "end").strip()
            user = self.app.session.current_user
            if not user:
                return

            try:
                database.submit_review(
                    job_id=job["job_id"],
                    employer_id=user["user_id"],
                    worker_id=applicant["worker_id"],
                    rating=rating_val,
                    comment=comment_val,
                )
                modal.destroy()
                self.show_alert(
                    title="Shift Completed & Paid",
                    message=f"Review successfully submitted for {applicant['worker_name']}. The shift is marked completed and confirmed paid.",
                )
                self.refresh_listings()
            except ValueError as e:
                self.show_alert("Review Submission Failed", str(e), is_error=True)

        ctk.CTkButton(
            btn_box,
            text="Cancel",
            font=FONT_BODY_BOLD,
            fg_color=COLOR_BTN_SECONDARY_BG,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            height=40,
            corner_radius=8,
            command=modal.destroy,
        ).pack(side="left", expand=True, fill="x", padx=(0, 6))

        ctk.CTkButton(
            btn_box,
            text="✓ Submit Review & Complete Shift",
            font=FONT_BODY_BOLD,
            fg_color=COLOR_SUCCESS,
            hover_color=COLOR_SUCCESS_HOVER,
            height=40,
            corner_radius=8,
            command=submit_review_action,
        ).pack(side="right", expand=True, fill="x", padx=(6, 0))

        ctk.CTkButton(
            btn_box,
            text="✓ Submit Review & Complete Shift",
            font=FONT_BODY_BOLD,
            fg_color=COLOR_SUCCESS,
            hover_color=COLOR_SUCCESS_HOVER,
            height=40,
            corner_radius=8,
            command=submit_review_action,
        ).pack(side="right", expand=True, fill="x", padx=(6, 0))


if __name__ == "__main__":
    from main import main
    main()
