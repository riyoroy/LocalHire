"""
Employer View for Local Hire.
Features Job Posting with backend blacklist validation, listings management,
applicant review with Haversine proximity, candidate decisions, and no-show reporting.
"""

import os
import shutil
import sys
import threading
import time
from tkinter import filedialog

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
    format_accuracy_label,
    resolve_coordinates,
    search_osm_location,
    validate_kerala_coordinates,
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

        # Multi-slot spot progress badge
        vacancies = int(job.get("vacancies") or 1)
        accepted_cnt = int(job.get("accepted_applicant_count") or 0)
        spot_bg = "#064e3b" if accepted_cnt < vacancies else "#78350f"
        spot_fg = "#34d399" if accepted_cnt < vacancies else "#fbbf24"
        ctk.CTkLabel(
            title_box,
            text=f" 👥 {accepted_cnt} / {vacancies} spots filled ",
            font=FONT_BADGE,
            fg_color=spot_bg,
            text_color=spot_fg,
            corner_radius=6,
        ).pack(side="left", padx=(0, 8))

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

        # Job Status Badge & Menu (Open / Closed)
        status_frame = ctk.CTkFrame(mid_row, fg_color="transparent")
        status_frame.pack(side="right")

        job_status = job["status"]
        j_badge_colors = {
            "open": ("#064e3b", "#34d399"),
            "closed": ("#78350f", "#fbbf24"),
            "filled": ("#0c4a6e", "#38bdf8"),
            "completed": ("#4c1d95", "#c4b5fd"),
            "cancelled": ("#450a0a", "#fca5a5"),
        }
        jb_bg, jb_fg = j_badge_colors.get(job_status, ("#1e293b", "#cbd5e1"))
        ctk.CTkLabel(
            status_frame,
            text=f" {job_status.upper()} ",
            font=FONT_BADGE,
            fg_color=jb_bg,
            text_color=jb_fg,
            corner_radius=6,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkLabel(status_frame, text="Status:", font=FONT_SMALL_BOLD, text_color=COLOR_MUTED_TEXT).pack(side="left", padx=(0, 6))

        status_options = ["open", "closed"]
        if job_status not in status_options:
            status_options.append(job_status)

        status_menu = ctk.CTkOptionMenu(
            status_frame,
            values=status_options,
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

        if job_status == "open":
            ctk.CTkButton(
                status_frame,
                text="Cancel Shift",
                font=FONT_SMALL_BOLD,
                width=92,
                height=28,
                fg_color=COLOR_BTN_SECONDARY_BG,
                hover_color=COLOR_DANGER,
                border_width=1,
                border_color=COLOR_BTN_SECONDARY_BORDER,
                corner_radius=6,
                command=lambda jid=job["job_id"], jtitle=job["title"]: self._handle_cancel_shift(jid, jtitle),
            ).pack(side="left", padx=(8, 0))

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

        # Clickable Rating Badge (e.g. '★ 4.8 (5 reviews)' or '★ New Worker')
        avg_rating = applicant.get("avg_rating")
        review_count = applicant.get("review_count", 0)
        if review_count and review_count > 0 and avg_rating is not None:
            rating_text = f"★ {avg_rating:.1f} ({review_count} {'review' if review_count == 1 else 'reviews'})"
            rating_bg = "#854d0e"  # Dark amber
            rating_hover = "#a16207"
            rating_fg = "#fef08a"  # Light yellow
        else:
            rating_text = "★ New Worker (0 reviews)"
            rating_bg = "#0369a1"  # Ocean blue
            rating_hover = "#0284c7"
            rating_fg = "#e0f2fe"

        rating_badge = ctk.CTkButton(
            name_line,
            text=rating_text,
            font=FONT_BADGE,
            fg_color=rating_bg,
            hover_color=rating_hover,
            text_color=rating_fg,
            corner_radius=6,
            height=24,
            width=10,
            cursor="hand2",
            command=lambda wid=applicant["worker_id"], wname=applicant["worker_name"]: self._open_worker_reviews_modal(
                wid, wname
            ),
        )
        rating_badge.pack(side="left", padx=(8, 0))

        # Calculate distance between worker locality and job locality
        dist_km = calculate_distance(
            applicant["worker_locality"],
            job["locality"],
            coords1=(applicant.get("worker_latitude"), applicant.get("worker_longitude")),
            coords2=(job.get("latitude"), job.get("longitude")),
        )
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

        ctk.CTkButton(
            right,
            text="🗺️ Map",
            font=FONT_SMALL_BOLD,
            width=72,
            height=30,
            fg_color=COLOR_BTN_SECONDARY_BG,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            corner_radius=6,
            command=lambda j=job, a=applicant: self.show_map_preview_modal(
                worker_label=a["worker_locality"],
                worker_lat=a.get("worker_latitude"),
                worker_lon=a.get("worker_longitude"),
                job_label=j["locality"],
                job_lat=j.get("latitude"),
                job_lon=j.get("longitude"),
                title=f"Proximity Map — {a['worker_name']}",
                show_worker_coords=False,
            ),
        ).pack(side="left", padx=(0, 6))

        app_status = applicant["status"]
        app_id = applicant["application_id"]
        is_job_open = job.get("status") == "open"

        if app_status == "pending":
            if is_job_open:
                # Accept Button
                ctk.CTkButton(
                    right,
                    text="✓ ACCEPT",
                    font=FONT_SMALL_BOLD,
                    width=88,
                    height=30,
                    fg_color=COLOR_SUCCESS,
                    hover_color=COLOR_SUCCESS_HOVER,
                    corner_radius=6,
                    command=lambda aid=app_id: self._handle_applicant_decision(aid, "accepted"),
                ).pack(side="left", padx=4)
            else:
                ctk.CTkLabel(
                    right,
                    text=" PENDING (JOB CLOSED) ",
                    font=FONT_BADGE,
                    fg_color=COLOR_SECONDARY,
                    text_color="#cbd5e1",
                    corner_radius=6,
                ).pack(side="left", padx=4)

            # Reject Button (allowed on pending applications even if job is closed)
            ctk.CTkButton(
                right,
                text="✕ REJECT",
                font=FONT_SMALL_BOLD,
                width=88,
                height=30,
                fg_color=COLOR_DANGER,
                hover_color=COLOR_DANGER_HOVER,
                corner_radius=6,
                command=lambda aid=app_id: self._handle_applicant_decision(aid, "rejected"),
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

            # Per-worker Pay & Complete button (requires screenshot proof)
            ctk.CTkButton(
                right,
                text="💳 Pay & Complete",
                font=FONT_SMALL_BOLD,
                width=135,
                height=30,
                fg_color=COLOR_SUCCESS,
                hover_color=COLOR_SUCCESS_HOVER,
                corner_radius=6,
                command=lambda j=job, a=applicant: self._open_pay_and_complete_modal(j, a),
            ).pack(side="left", padx=4)

            # Report Issue (No-Show) button
            ctk.CTkButton(
                right,
                text="Report Issue",
                font=FONT_SMALL_BOLD,
                width=105,
                height=30,
                fg_color=COLOR_DANGER,
                hover_color=COLOR_DANGER_HOVER,
                corner_radius=6,
                command=lambda j=job, a=applicant: self._open_no_show_modal(j, a),
            ).pack(side="left", padx=4)

        elif app_status == "rejected":
            ctk.CTkLabel(
                right,
                text=" REJECTED ",
                font=FONT_BADGE,
                fg_color=COLOR_DANGER,
                text_color="#ffffff",
                corner_radius=6,
            ).pack(side="left", padx=6)

        elif app_status == "completed":
            p_status = applicant.get("payment_status", "unpaid")
            proof_path = applicant.get("payment_proof_path")

            p_badge_map = {
                "pending_confirmation": ("PENDING CONFIRMATION", "#78350f", "#fbbf24"),
                "confirmed": ("PAID & CONFIRMED", "#064e3b", "#34d399"),
                "disputed": ("PAYMENT DISPUTED", COLOR_DANGER, "#ffffff"),
                "unpaid": ("UNPAID", "#78350f", "#fbbf24"),
            }
            p_txt, p_bg, p_fg = p_badge_map.get(p_status, ("COMPLETED", "#7c3aed", "#ffffff"))
            ctk.CTkLabel(
                right,
                text=f" {p_txt} ",
                font=FONT_BADGE,
                fg_color=p_bg,
                text_color=p_fg,
                corner_radius=6,
            ).pack(side="left", padx=4)

            if proof_path:
                ctk.CTkButton(
                    right,
                    text="🖼️ Proof",
                    font=FONT_SMALL_BOLD,
                    width=75,
                    height=30,
                    fg_color=COLOR_BTN_SECONDARY_BG,
                    hover_color=COLOR_BTN_SECONDARY_HOVER,
                    border_width=1,
                    border_color=COLOR_BTN_SECONDARY_BORDER,
                    corner_radius=6,
                    command=lambda pp=proof_path, a=applicant, j=job: self.show_image_preview_modal(
                        title=f"Payment Proof — {a['worker_name']}",
                        image_path=pp,
                        subtitle=f"Shift: {j['title']}  •  Amount: ₹{j['payment']:.0f}",
                    ),
                ).pack(side="left", padx=3)

            if p_status == "unpaid":
                ctk.CTkButton(
                    right,
                    text="💳 Pay & Complete",
                    font=FONT_SMALL_BOLD,
                    width=130,
                    height=30,
                    fg_color=COLOR_SUCCESS,
                    hover_color=COLOR_SUCCESS_HOVER,
                    corner_radius=6,
                    command=lambda j=job, a=applicant: self._open_pay_and_complete_modal(j, a),
                ).pack(side="left", padx=3)
            elif p_status == "pending_confirmation":
                ctk.CTkButton(
                    right,
                    text="Report Unconfirmed Receipt",
                    font=FONT_SMALL_BOLD,
                    width=165,
                    height=30,
                    fg_color=COLOR_BTN_SECONDARY_BG,
                    hover_color=COLOR_DANGER,
                    border_width=1,
                    border_color=COLOR_BTN_SECONDARY_BORDER,
                    corner_radius=6,
                    command=lambda j=job, a=applicant: self._open_unconfirmed_payment_modal(j, a),
                ).pack(side="left", padx=3)

            ctk.CTkButton(
                right,
                text="★ Leave Review",
                font=FONT_SMALL_BOLD,
                width=110,
                height=30,
                fg_color=COLOR_PRIMARY,
                hover_color=COLOR_PRIMARY_HOVER,
                corner_radius=6,
                command=lambda j=job, a=applicant: self._open_review_modal(j, a),
            ).pack(side="left", padx=3)

            ctk.CTkButton(
                right,
                text="Report Issue",
                font=FONT_SMALL_BOLD,
                width=95,
                height=30,
                fg_color=COLOR_BTN_SECONDARY_BG,
                hover_color=COLOR_DANGER,
                border_width=1,
                border_color=COLOR_BTN_SECONDARY_BORDER,
                corner_radius=6,
                command=lambda j=job, a=applicant: self._open_no_show_modal(j, a),
            ).pack(side="left", padx=3)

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

        if decision == "accepted":
            title = "Confirm Acceptance"
            msg = "Are you sure you want to accept this applicant?\n\nAccepting this applicant will automatically close the job listing to new applications."
            confirm_txt = "Yes, Accept"
            is_danger = False
        else:
            title = "Confirm Rejection"
            msg = "Are you sure you want to reject this applicant?"
            confirm_txt = "Yes, Reject"
            is_danger = True

        def execute_decision() -> None:
            try:
                database.update_application_status(
                    application_id=app_id,
                    new_status=decision,
                    employer_id=user["user_id"],
                )
                self.refresh_listings()
            except ValueError as e:
                self.show_alert("Action Failed", str(e), is_error=True)
                self.refresh_listings()

        self.show_confirm_dialog(
            title=title,
            message=msg,
            confirm_text=confirm_txt,
            is_danger=is_danger,
            on_confirm=execute_decision,
        )

    def _update_job_status(self, job_id: int, new_status: str) -> None:
        user = self.app.session.current_user
        if not user:
            return

        try:
            database.update_job_status(job_id=job_id, new_status=new_status, employer_id=user["user_id"])
            self.refresh_listings()
        except ValueError as e:
            self.show_alert("Status Update Failed", str(e), is_error=True)

    def _handle_cancel_shift(self, job_id: int, job_title: str) -> None:
        user = self.app.session.current_user
        if not user:
            return

        def do_cancel() -> None:
            try:
                database.update_job_status(job_id=job_id, new_status="cancelled", employer_id=user["user_id"])
                self.refresh_listings()
                self.show_alert("Shift Cancelled", f"'{job_title}' has been cancelled and closed to new applicants.")
            except ValueError as e:
                self.show_alert("Cancellation Failed", str(e), is_error=True)

        self.show_confirm_dialog(
            title="Cancel Shift",
            message=f"Are you sure you want to cancel '{job_title}'? Workers will no longer be able to apply.",
            confirm_text="Yes, Cancel Shift",
            is_danger=True,
            on_confirm=do_cancel,
        )

    def _handle_complete_shift(self, job_id: int, job_title: str) -> None:
        user = self.app.session.current_user
        if not user:
            return

        def do_complete() -> None:
            try:
                database.complete_shift(job_id=job_id, employer_id=user["user_id"])
                self.refresh_listings()
                self.show_alert(
                    "Shift Completed",
                    f"'{job_title}' is marked completed! You can now leave reviews for your workers.",
                )
            except ValueError as e:
                self.show_alert("Completion Failed", str(e), is_error=True)

        self.show_confirm_dialog(
            title="Mark Shift Completed",
            message=f"Mark '{job_title}' as completed for all accepted workers? This will unlock Leave Review.",
            confirm_text="Yes, Mark Completed",
            is_danger=False,
            on_confirm=do_complete,
        )

    # ==========================================================================
    # TAB 2: POST NEW JOB
    # ==========================================================================
    def _build_post_job_tab(self) -> None:
        tab = self.tab_post_job

        scroll = ctk.CTkScrollableFrame(
            tab,
            fg_color="transparent",
            scrollbar_button_color="#1e293b",
            scrollbar_button_hover_color="#334155",
        )
        scroll.pack(fill="both", expand=True, padx=2, pady=2)

        card = ctk.CTkFrame(
            scroll,
            fg_color=COLOR_CARD_ALT,
            corner_radius=12,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        card.pack(fill="x", padx=14, pady=10)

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
        pay_box.pack(side="left", fill="x", expand=True, padx=8)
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

        # Number of Workers Needed (Vacancies)
        vac_box = ctk.CTkFrame(row1, fg_color="transparent")
        vac_box.pack(side="left", fill="x", expand=True, padx=(8, 0))
        ctk.CTkLabel(vac_box, text="Workers Needed", font=FONT_BODY_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w", pady=(0, 2))
        self.job_vacancies_entry = ctk.CTkEntry(
            vac_box,
            placeholder_text="e.g. 1",
            height=38,
            font=FONT_BODY,
            fg_color=COLOR_INPUT_BG,
            border_color="#334155",
            border_width=1,
            corner_radius=8,
        )
        self.job_vacancies_entry.insert(0, "1")
        self.job_vacancies_entry.pack(fill="x")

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
            command=self._on_job_locality_changed,
            height=38,
            font=FONT_BODY,
            fg_color=COLOR_INPUT_BG,
            button_color=COLOR_PRIMARY,
            button_hover_color=COLOR_PRIMARY_HOVER,
            corner_radius=8,
        )
        self.job_locality_menu.pack(fill="x")
        self.job_locality_menu.set(initial_locs[0])

        # Precise Workplace Location & OSM Lookup
        ctk.CTkLabel(content, text="Precise Workplace Address / Landmark", font=FONT_BODY_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w", pady=(0, 2))
        osm_row = ctk.CTkFrame(content, fg_color="transparent")
        osm_row.pack(fill="x", pady=(0, 10))

        self.job_precise_loc_entry = ctk.CTkEntry(
            osm_row,
            placeholder_text="e.g. Lulu Mall Edappally or specific street/landmark",
            height=38,
            font=FONT_BODY,
            fg_color=COLOR_INPUT_BG,
            border_color="#334155",
            border_width=1,
            corner_radius=8,
        )
        self.job_precise_loc_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.job_precise_loc_entry.insert(0, initial_locs[0])

        ctk.CTkButton(
            osm_row,
            text="🔍 Lookup OSM",
            width=125,
            height=38,
            font=FONT_SMALL_BOLD,
            fg_color=COLOR_BTN_SECONDARY_BG,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            corner_radius=8,
            command=self._lookup_job_osm,
        ).pack(side="right")

        # Latitude & Longitude Row
        coord_box = ctk.CTkFrame(content, fg_color="transparent")
        coord_box.pack(fill="x", pady=(0, 6))

        lat_col = ctk.CTkFrame(coord_box, fg_color="transparent")
        lat_col.pack(side="left", fill="x", expand=True, padx=(0, 8))
        ctk.CTkLabel(lat_col, text="Latitude", font=FONT_SMALL_BOLD, text_color=COLOR_MUTED_TEXT).pack(anchor="w", pady=(0, 2))
        self.job_lat_entry = ctk.CTkEntry(
            lat_col,
            height=36,
            font=FONT_BODY,
            fg_color=COLOR_INPUT_BG,
            border_color="#334155",
            border_width=1,
            corner_radius=8,
        )
        self.job_lat_entry.pack(fill="x")

        lon_col = ctk.CTkFrame(coord_box, fg_color="transparent")
        lon_col.pack(side="left", fill="x", expand=True, padx=(8, 0))
        ctk.CTkLabel(lon_col, text="Longitude", font=FONT_SMALL_BOLD, text_color=COLOR_MUTED_TEXT).pack(anchor="w", pady=(0, 2))
        self.job_lon_entry = ctk.CTkEntry(
            lon_col,
            height=36,
            font=FONT_BODY,
            fg_color=COLOR_INPUT_BG,
            border_color="#334155",
            border_width=1,
            corner_radius=8,
        )
        self.job_lon_entry.pack(fill="x")

        self.job_osm_status_lbl = ctk.CTkLabel(content, text="", font=FONT_SMALL, text_color=COLOR_MUTED_TEXT)
        self.job_osm_status_lbl.pack(anchor="w", pady=(0, 8))

        self.job_location_accuracy = "approximate"
        self._on_job_locality_changed(initial_locs[0])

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
            self._on_job_locality_changed(localities[0])

    def _on_job_locality_changed(self, selected_locality: str) -> None:
        if hasattr(self, "job_precise_loc_entry"):
            self.job_precise_loc_entry.delete(0, "end")
            self.job_precise_loc_entry.insert(0, selected_locality)
        coords = resolve_coordinates(selected_locality)
        if coords and hasattr(self, "job_lat_entry"):
            self.job_lat_entry.delete(0, "end")
            self.job_lat_entry.insert(0, f"{coords[0]:.6f}")
            self.job_lon_entry.delete(0, "end")
            self.job_lon_entry.insert(0, f"{coords[1]:.6f}")
            self.job_location_accuracy = "approximate"

    def _lookup_job_osm(self) -> None:
        query = self.job_precise_loc_entry.get().strip()
        if not query:
            self.job_osm_status_lbl.configure(text="Enter a workplace address or landmark to search.", text_color=COLOR_WARNING)
            return
        self.job_osm_status_lbl.configure(text="Searching OpenStreetMap...", text_color=COLOR_MUTED_TEXT)
        dist_hint = self.job_district_menu.get().strip()

        def worker() -> None:
            try:
                res = search_osm_location(query, district_hint=dist_hint)
                err = ""
            except Exception as exc:
                res = None
                err = str(exc)

            def done() -> None:
                if not self.winfo_exists():
                    return
                if res:
                    if res["district"] in DISTRICTS:
                        self.job_district_menu.set(res["district"])
                        locs = LOCALITIES_BY_DISTRICT.get(res["district"], [])
                        self.job_locality_menu.configure(values=locs)
                        if locs:
                            self.job_locality_menu.set(locs[0])
                    self.job_precise_loc_entry.delete(0, "end")
                    self.job_precise_loc_entry.insert(0, res["label"])
                    self.job_lat_entry.delete(0, "end")
                    self.job_lat_entry.insert(0, f"{res['latitude']:.6f}")
                    self.job_lon_entry.delete(0, "end")
                    self.job_lon_entry.insert(0, f"{res['longitude']:.6f}")
                    self.job_location_accuracy = "address"
                    self.job_osm_status_lbl.configure(
                        text=f"Found: {res['label']} — confirm on map when publishing.",
                        text_color=COLOR_SUCCESS,
                    )
                elif err:
                    self.job_osm_status_lbl.configure(text=f"OSM lookup failed: {err}", text_color=COLOR_WARNING)
                else:
                    self.job_osm_status_lbl.configure(
                        text="No unambiguous Kerala match found. Refine your search or choose a preset.",
                        text_color=COLOR_WARNING,
                    )

            if self.winfo_exists():
                self.after(0, done)

        threading.Thread(target=worker, daemon=True).start()

    def _handle_create_job(self) -> None:
        """Validates shift details, opens map confirmation, and creates job on confirm."""
        user = self.app.session.current_user
        if not user:
            return

        title = self.job_title_entry.get().strip()
        category = self.job_category_menu.get().strip()
        district = self.job_district_menu.get().strip()
        locality = self.job_precise_loc_entry.get().strip() or self.job_locality_menu.get().strip()
        job_date = self.job_date_entry.get().strip()
        start_time = self.job_start_entry.get().strip()
        end_time = self.job_end_entry.get().strip()
        pay_str = self.job_pay_entry.get().strip()

        if not title:
            self.show_alert("Validation Error", "Job title is required.", is_error=True)
            return

        if not locality:
            self.show_alert("Validation Error", "Workplace location is required.", is_error=True)
            return

        try:
            payment = float(pay_str)
            if payment <= 0:
                raise ValueError()
        except ValueError:
            self.show_alert("Validation Error", "Payment must be a positive number.", is_error=True)
            return

        try:
            vac_val = int(self.job_vacancies_entry.get().strip())
            if vac_val < 1:
                raise ValueError()
        except ValueError:
            self.show_alert("Validation Error", "Number of workers needed must be an integer >= 1.", is_error=True)
            return

        try:
            lat_val, lon_val = validate_kerala_coordinates(self.job_lat_entry.get(), self.job_lon_entry.get())
        except ValueError as e:
            self.show_alert("Invalid Coordinates", str(e), is_error=True)
            return

        # Determine initial accuracy (if user manually edited coordinates away from preset)
        acc_val = getattr(self, "job_location_accuracy", "approximate")
        preset_coords = resolve_coordinates(self.job_locality_menu.get().strip())
        if acc_val == "approximate" and preset_coords:
            if abs(lat_val - preset_coords[0]) > 1e-5 or abs(lon_val - preset_coords[1]) > 1e-5:
                acc_val = "exact"

        def on_confirmed(c_label: str, final_lat: float, final_lon: float, final_acc: str) -> None:
            try:
                database.create_job(
                    employer_id=user["user_id"],
                    title=title,
                    category=category,
                    district=district,
                    locality=c_label,
                    job_date=job_date,
                    start_time=start_time,
                    end_time=end_time,
                    payment=payment,
                    latitude=final_lat,
                    longitude=final_lon,
                    location_accuracy=final_acc,
                    vacancies=vac_val,
                )
                self.show_alert(
                    title="Shift Published",
                    message=f"'{title}' ({vac_val} spot{'s' if vac_val > 1 else ''}) published at {c_label} ({format_accuracy_label(final_acc)}).",
                )
                self.job_title_entry.delete(0, "end")
                self.job_pay_entry.delete(0, "end")
                self.job_vacancies_entry.delete(0, "end")
                self.job_vacancies_entry.insert(0, "1")
                self.refresh_listings()
                self.tabview.set("  My Listings & Applicants  ")
            except ValueError as e:
                self.show_alert(title="Creation Blocked", message=str(e), is_error=True)
                self.app.session.refresh()

        self.show_location_picker_modal(
            location_label=locality,
            latitude=lat_val,
            longitude=lon_val,
            accuracy=acc_val,
            marker_color="red",
            title=f"Confirm Workplace Location — {title}",
            on_confirm=on_confirmed,
        )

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


    # ==========================================================================
    # MODAL: VIEW WORKER REVIEWS (READ-ONLY FOR EMPLOYERS)
    # ==========================================================================
    def _open_worker_reviews_modal(self, worker_id: int, worker_name: str) -> None:
        """Opens a scrollable modal displaying the selected worker's previous reviews."""
        rating_data = database.get_worker_rating(worker_id)
        reviews = database.get_worker_reviews(worker_id)

        modal = self.show_modal(title=f"Worker Reviews — {worker_name}", width=600, height=560)
        modal.resizable(True, True)

        card = ctk.CTkFrame(
            modal,
            fg_color=COLOR_CARD,
            corner_radius=14,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        card.pack(fill="both", expand=True, padx=16, pady=16)

        # Bottom Close Button
        btn_box = ctk.CTkFrame(card, fg_color="transparent")
        btn_box.pack(side="bottom", fill="x", padx=16, pady=(8, 14))

        ctk.CTkButton(
            btn_box,
            text="Close",
            font=FONT_BODY_BOLD,
            width=120,
            height=36,
            fg_color=COLOR_BTN_SECONDARY_BG,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            corner_radius=8,
            command=modal.destroy,
        ).pack(side="right")

        # Header Summary Card
        summary = ctk.CTkFrame(
            card,
            fg_color=COLOR_CARD_ALT,
            corner_radius=10,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        summary.pack(fill="x", padx=16, pady=(14, 10))

        s_inner = ctk.CTkFrame(summary, fg_color="transparent")
        s_inner.pack(fill="x", padx=14, pady=12)

        top_s = ctk.CTkFrame(s_inner, fg_color="transparent")
        top_s.pack(fill="x")

        ctk.CTkLabel(
            top_s,
            text=f"Worker Reviews — {worker_name}",
            font=FONT_SECTION,
            text_color=COLOR_TITLE_TEXT,
        ).pack(side="left")

        if rating_data.review_count > 0 and rating_data.avg_rating is not None:
            overall_txt = f"★ {rating_data.avg_rating:.1f} ({rating_data.review_count} {'review' if rating_data.review_count == 1 else 'reviews'})"
            overall_col = "#fbbf24"
        else:
            overall_txt = "No reviews yet"
            overall_col = "#38bdf8"

        ctk.CTkLabel(
            top_s,
            text=overall_txt,
            font=FONT_BODY_BOLD,
            text_color=overall_col,
        ).pack(side="right")

        # Scrollable Reviews List
        reviews_scroll = ctk.CTkScrollableFrame(
            card,
            fg_color="transparent",
            scrollbar_button_color="#1e293b",
            scrollbar_button_hover_color="#334155",
        )
        reviews_scroll.pack(fill="both", expand=True, padx=12, pady=(0, 6))

        if not reviews:
            self.create_empty_state(
                reviews_scroll,
                title="No Reviews Yet",
                subtitle="No reviews available for this worker yet.",
                icon="⭐",
            )
            return

        for r in reviews:
            r_card = ctk.CTkFrame(
                reviews_scroll,
                fg_color=COLOR_CARD_ALT,
                corner_radius=10,
                border_width=1,
                border_color=COLOR_BORDER,
            )
            r_card.pack(fill="x", padx=4, pady=5)

            r_box = ctk.CTkFrame(r_card, fg_color="transparent")
            r_box.pack(fill="x", padx=14, pady=12)

            top_r = ctk.CTkFrame(r_box, fg_color="transparent")
            top_r.pack(fill="x")

            stars_str = "★" * int(r["rating"]) + "☆" * (5 - int(r["rating"]))
            ctk.CTkLabel(
                top_r,
                text=f"{stars_str} ({r['rating']}/5)",
                font=FONT_BODY_BOLD,
                text_color="#fbbf24",
            ).pack(side="left")

            ctk.CTkLabel(
                top_r,
                text=f"Employer: {r['employer_name']}",
                font=FONT_SMALL_BOLD,
                text_color=COLOR_TITLE_TEXT,
            ).pack(side="left", padx=(12, 0))

            if r.get("created_at"):
                ctk.CTkLabel(
                    top_r,
                    text=str(r["created_at"]),
                    font=FONT_SMALL,
                    text_color=COLOR_MUTED_TEXT,
                ).pack(side="right")

            ctk.CTkLabel(
                r_box,
                text=f"Shift: {r['job_title']}",
                font=FONT_SMALL,
                text_color=COLOR_MUTED_TEXT,
            ).pack(anchor="w", pady=(4, 2))

            remark_txt = r.get("comment") or "No written remark provided."
            remark_col = COLOR_BODY_TEXT if r.get("comment") else COLOR_MUTED_TEXT
            ctk.CTkLabel(
                r_box,
                text=remark_txt,
                font=FONT_BODY,
                text_color=remark_col,
                wraplength=490,
                justify="left",
            ).pack(anchor="w", pady=(2, 0))

    # ==========================================================================
    # MODAL: PAY & COMPLETE (MANDATORY SCREENSHOT PROOF)
    # ==========================================================================
    def _open_pay_and_complete_modal(self, job: Dict[str, Any], applicant: Dict[str, Any]) -> None:
        """Requires employer to attach a payment screenshot before marking worker completed."""
        user = self.app.session.current_user
        if not user:
            return

        modal = self.show_modal(title="Pay & Complete Worker Shift", width=560, height=560)
        modal.resizable(True, True)

        card = ctk.CTkFrame(modal, fg_color=COLOR_CARD, corner_radius=14, border_width=1, border_color=COLOR_BORDER)
        card.pack(fill="both", expand=True, padx=16, pady=16)

        btn_box = ctk.CTkFrame(card, fg_color="transparent")
        btn_box.pack(side="bottom", fill="x", padx=16, pady=(8, 14))

        content = ctk.CTkFrame(card, fg_color="transparent")
        content.pack(side="top", fill="both", expand=True, padx=16, pady=(14, 0))

        ctk.CTkLabel(content, text="Submit Payment Screenshot", font=FONT_SECTION, text_color=COLOR_TITLE_TEXT).pack(anchor="w")
        ctk.CTkLabel(
            content,
            text="Attach proof of payout (UPI/bank transfer screenshot). Worker will be asked to confirm receipt.",
            font=FONT_SMALL,
            text_color=COLOR_MUTED_TEXT,
            wraplength=500,
            justify="left",
        ).pack(anchor="w", pady=(2, 10))

        summary = ctk.CTkFrame(content, fg_color=COLOR_CARD_ALT, corner_radius=10, border_width=1, border_color=COLOR_BORDER)
        summary.pack(fill="x", pady=(0, 12))
        s_in = ctk.CTkFrame(summary, fg_color="transparent")
        s_in.pack(fill="x", padx=12, pady=10)
        ctk.CTkLabel(s_in, text=f"Shift: {job['title']}", font=FONT_BODY_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w")
        ctk.CTkLabel(s_in, text=f"Worker: {applicant['worker_name']} (📞 {applicant['worker_phone']})", font=FONT_SMALL, text_color=COLOR_MUTED_TEXT).pack(anchor="w")
        ctk.CTkLabel(s_in, text=f"Agreed Shift Pay: ₹{job['payment']:.0f}", font=FONT_BODY_BOLD, text_color=COLOR_SUCCESS).pack(anchor="w", pady=(2, 0))

        selected_file: Dict[str, Optional[str]] = {"path": None}

        pick_row = ctk.CTkFrame(content, fg_color="transparent")
        pick_row.pack(fill="x", pady=(0, 8))

        file_lbl = ctk.CTkLabel(pick_row, text="No screenshot selected", font=FONT_SMALL, text_color=COLOR_WARNING)
        file_lbl.pack(side="left", fill="x", expand=True)

        preview_box = ctk.CTkFrame(content, fg_color="#0f172a", corner_radius=10, border_width=1, border_color=COLOR_BORDER, height=220)
        preview_box.pack(fill="both", expand=True, pady=(0, 6))
        preview_box.pack_propagate(False)

        preview_lbl = ctk.CTkLabel(preview_box, text="Screenshot preview will appear here", font=FONT_SMALL, text_color=COLOR_MUTED_TEXT)
        preview_lbl.place(relx=0.5, rely=0.5, anchor="center")

        def choose_screenshot() -> None:
            path = filedialog.askopenfilename(
                parent=modal,
                title="Select Payment Screenshot",
                filetypes=[("Image files", "*.png *.jpg *.jpeg *.webp")],
            )
            if not path:
                return
            selected_file["path"] = path
            file_lbl.configure(text=os.path.basename(path), text_color=COLOR_SUCCESS)
            ctk_img = self.load_proof_ctk_image(path, max_size=(460, 200))
            if ctk_img is not None:
                preview_lbl.configure(image=ctk_img, text="")
                preview_lbl.image = ctk_img

        ctk.CTkButton(
            pick_row,
            text="📎 Choose Screenshot",
            width=160,
            height=34,
            font=FONT_SMALL_BOLD,
            fg_color=COLOR_PRIMARY,
            hover_color=COLOR_PRIMARY_HOVER,
            corner_radius=8,
            command=choose_screenshot,
        ).pack(side="right")

        def submit_payout() -> None:
            src_path = selected_file["path"]
            if not src_path or not os.path.exists(src_path):
                self.show_alert("Screenshot Required", "Please attach a payment screenshot before marking paid.", is_error=True)
                return

            ext = os.path.splitext(src_path)[1].lower()
            if ext not in (".png", ".jpg", ".jpeg", ".webp"):
                self.show_alert("Invalid File", "Supported formats: .png, .jpg, .jpeg, .webp", is_error=True)
                return

            os.makedirs(database.PROOFS_DIR, exist_ok=True)
            app_id = applicant["application_id"]
            filename = f"app_{app_id}_{int(time.time())}{ext}"
            dest_abs = os.path.join(database.PROOFS_DIR, filename)
            rel_path = os.path.join("assets", "proofs", filename).replace("\\", "/")

            try:
                shutil.copy2(src_path, dest_abs)
                database.mark_application_paid_and_completed(
                    application_id=app_id,
                    employer_id=user["user_id"],
                    proof_relative_path=rel_path,
                )
                modal.destroy()
                self.refresh_listings()
                self.show_alert(
                    "Payment Proof Submitted",
                    f"Screenshot saved for {applicant['worker_name']}. Status is now 'Completed (Pending Worker Confirmation)' and Leave Review is unlocked.",
                )
            except Exception as e:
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
            text="✓ Submit Proof & Complete",
            font=FONT_BODY_BOLD,
            height=38,
            fg_color=COLOR_SUCCESS,
            hover_color=COLOR_SUCCESS_HOVER,
            corner_radius=8,
            command=submit_payout,
        ).pack(side="right", expand=True, fill="x", padx=(6, 0))

    # ==========================================================================
    # MODAL: REPORT UNCONFIRMED PAYMENT RECEIPT
    # ==========================================================================
    def _open_unconfirmed_payment_modal(self, job: Dict[str, Any], applicant: Dict[str, Any]) -> None:
        """Allows employer to escalate to Admin when worker refuses to confirm a valid payout."""
        modal = self.show_modal(title="Report Unconfirmed Receipt", width=500, height=440)

        card = ctk.CTkFrame(modal, fg_color=COLOR_CARD, corner_radius=14, border_width=1, border_color=COLOR_BORDER)
        card.pack(fill="both", expand=True, padx=16, pady=16)

        btn_box = ctk.CTkFrame(card, fg_color="transparent")
        btn_box.pack(side="bottom", fill="x", padx=16, pady=(8, 14))

        content = ctk.CTkFrame(card, fg_color="transparent")
        content.pack(side="top", fill="both", expand=True, padx=16, pady=(14, 0))

        ctk.CTkLabel(content, text="Escalate Unconfirmed Payment", font=FONT_SECTION, text_color=COLOR_TITLE_TEXT).pack(anchor="w")
        ctk.CTkLabel(
            content,
            text="Admin will inspect your uploaded payment screenshot. Verified false non-confirmation issues a strike to the worker.",
            font=FONT_SMALL,
            text_color=COLOR_MUTED_TEXT,
            wraplength=450,
            justify="left",
        ).pack(anchor="w", pady=(2, 10))

        info = ctk.CTkFrame(content, fg_color=COLOR_CARD_ALT, corner_radius=8, border_width=1, border_color=COLOR_BORDER)
        info.pack(fill="x", pady=(0, 10))
        in_box = ctk.CTkFrame(info, fg_color="transparent")
        in_box.pack(fill="x", padx=12, pady=10)
        ctk.CTkLabel(in_box, text=f"Shift: {job['title']}", font=FONT_BODY_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w")
        ctk.CTkLabel(in_box, text=f"Worker: {applicant['worker_name']} (📞 {applicant['worker_phone']})", font=FONT_SMALL, text_color=COLOR_MUTED_TEXT).pack(anchor="w")
        ctk.CTkLabel(in_box, text=f"Agreed Pay: ₹{job['payment']:.0f}", font=FONT_BODY_BOLD, text_color=COLOR_SUCCESS).pack(anchor="w")

        ctk.CTkLabel(content, text="Dispute Statement", font=FONT_BODY_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w", pady=(4, 2))
        details_box = ctk.CTkTextbox(
            content,
            height=95,
            font=FONT_BODY,
            fg_color=COLOR_INPUT_BG,
            border_color="#334155",
            border_width=1,
            corner_radius=8,
        )
        details_box.pack(fill="x", pady=(0, 8))
        details_box.insert("1.0", "Paid agreed shift wage and uploaded transfer screenshot, but worker has not confirmed receipt.")

        def submit_unconfirmed() -> None:
            details_text = details_box.get("1.0", "end").strip()
            user = self.app.session.current_user
            if not user:
                return
            try:
                database.file_complaint(
                    complaint_type="unconfirmed_payment",
                    job_id=job["job_id"],
                    complainant_id=user["user_id"],
                    accused_id=applicant["worker_id"],
                    details=details_text,
                    agreed_payment=float(job["payment"]),
                    application_id=applicant["application_id"],
                )
                modal.destroy()
                self.refresh_listings()
                self.refresh_disputes_tab()
                self.show_alert(
                    "Dispute Submitted",
                    "Your unconfirmed receipt dispute has been sent to the Admin review queue.",
                )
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
            text="Submit to Admin",
            font=FONT_BODY_BOLD,
            height=38,
            fg_color=COLOR_DANGER,
            hover_color=COLOR_DANGER_HOVER,
            corner_radius=8,
            command=submit_unconfirmed,
        ).pack(side="right", expand=True, fill="x", padx=(6, 0))


if __name__ == "__main__":
    from main import main
    main()
