"""
Administrator Console View for Local Hire.
Features System Metric Cards, Wage Disputes Review with Employer Blacklisting,
No-Show Disputes Review with Worker Strike Issuance, and Strike Reversals.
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


class AdminView(BaseView):
    """Console interface for System Administrators."""

    def __init__(self, master: Any, app: Any, **kwargs: Any) -> None:
        super().__init__(master, app, **kwargs)
        self.pack(fill="both", expand=True)

        self._build_ui()

    def _build_ui(self) -> None:
        """Constructs admin header, system metrics cards, and tabview navigation."""
        self.create_header(
            title="Administrator Console",
            subtitle="Oversee platform health, adjudicate bilateral disputes, and enforce sanctions.",
        )

        # Top System Metrics Dashboard
        self.metrics_container = ctk.CTkFrame(self, fg_color="transparent")
        self.metrics_container.pack(fill="x", padx=20, pady=(0, 10))
        self._render_metrics()

        # Tab Navigation
        self.tabview = ctk.CTkTabview(
            self,
            **TABVIEW_STYLE,
        )
        self.tabview.pack(fill="both", expand=True, padx=20, pady=(0, 14))

        self.tab_wage = self.tabview.add("  Wage Disputes  ")
        self.tab_noshow = self.tabview.add("  No-Show Disputes  ")
        self.tab_strikes = self.tabview.add("  Strikes & Sanctions  ")
        self.tab_users = self.tabview.add("  User Directory  ")

        self._build_wage_disputes_tab()
        self._build_noshow_disputes_tab()
        self._build_strikes_tab()
        self._build_users_tab()

    # ==========================================================================
    # METRICS DASHBOARD
    # ==========================================================================
    def _render_metrics(self) -> None:
        for w in self.metrics_container.winfo_children():
            w.destroy()

        metrics = database.get_admin_metrics()

        cards_data = [
            (
                "REGISTERED USERS",
                f"{metrics['total_workers']} Workers",
                f"{metrics['total_employers']} Employers",
                "#38bdf8",
            ),
            (
                "SHIFT LISTINGS",
                f"{metrics['open_jobs']} Open Shifts",
                f"{metrics['total_jobs']} Total Posted",
                "#34d399",
            ),
            (
                "PENDING ARBITRATIONS",
                f"{metrics['pending_wage_disputes']} Wage Disputes",
                f"{metrics['pending_no_show_disputes']} No-Shows",
                "#fbbf24",
            ),
            (
                "SANCTIONS & STRIKES",
                f"{metrics['blacklisted_employers']} Blacklisted",
                f"{metrics['suspended_workers']} Suspended  •  {metrics['active_strikes']} Strikes",
                "#f87171",
            ),
        ]

        grid = ctk.CTkFrame(self.metrics_container, fg_color="transparent")
        grid.pack(fill="x")

        for idx, (tag, val1, val2, accent_color) in enumerate(cards_data):
            c = ctk.CTkFrame(
                grid,
                fg_color=COLOR_CARD_ALT,
                corner_radius=12,
                border_width=1,
                border_color=COLOR_BORDER,
            )
            c.pack(side="left", fill="both", expand=True, padx=(0 if idx == 0 else 8, 0))

            pad = ctk.CTkFrame(c, fg_color="transparent")
            pad.pack(fill="both", expand=True, padx=14, pady=12)

            ctk.CTkLabel(pad, text=tag, font=FONT_BADGE, text_color=COLOR_MUTED_TEXT).pack(anchor="w")
            ctk.CTkLabel(pad, text=val1, font=("Segoe UI", 18, "bold"), text_color=accent_color).pack(anchor="w", pady=(3, 0))
            ctk.CTkLabel(pad, text=val2, font=FONT_SMALL, text_color=COLOR_MUTED_TEXT).pack(anchor="w")

    def refresh_all(self) -> None:
        """Refreshes metrics and all sub-views."""
        self._render_metrics()
        self.refresh_wage_disputes()
        self.refresh_noshow_disputes()
        self.refresh_strikes()
        self.refresh_users()

    # ==========================================================================
    # TAB 1: WAGE DISPUTES REVIEW
    # ==========================================================================
    def _build_wage_disputes_tab(self) -> None:
        tab = self.tab_wage

        top = ctk.CTkFrame(tab, fg_color="transparent")
        top.pack(fill="x", padx=8, pady=(6, 10))

        ctk.CTkLabel(
            top,
            text="Worker Non-Payment Claims: Verifying a wage theft complaint permanently blacklists the employer.",
            font=FONT_BODY,
            text_color=COLOR_MUTED_TEXT,
        ).pack(side="left")

        ctk.CTkButton(
            top,
            text="🔄 Refresh",
            width=90,
            height=32,
            font=FONT_SMALL_BOLD,
            fg_color=COLOR_BTN_SECONDARY_BG,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            corner_radius=8,
            command=self.refresh_wage_disputes,
        ).pack(side="right")

        self.wage_scroll = ctk.CTkScrollableFrame(
            tab,
            fg_color="transparent",
            scrollbar_button_color="#1e293b",
            scrollbar_button_hover_color="#334155",
        )
        self.wage_scroll.pack(fill="both", expand=True, padx=2, pady=2)

        self.refresh_wage_disputes()

    def refresh_wage_disputes(self) -> None:
        for w in self.wage_scroll.winfo_children():
            w.destroy()

        complaints = database.get_all_complaints(complaint_type="payment_disputes")

        if not complaints:
            self.create_empty_state(
                self.wage_scroll,
                title="No Payment Disputes",
                subtitle="No non-payment or unconfirmed-receipt complaints currently filed in the system.",
                icon="🛡️",
            )
            return

        for c in complaints:
            self._render_wage_complaint_card(c)

    def _render_wage_complaint_card(self, c: Dict[str, Any]) -> None:
        card = ctk.CTkFrame(
            self.wage_scroll,
            fg_color=COLOR_CARD_ALT,
            corner_radius=12,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        card.pack(fill="x", padx=6, pady=6)

        content = ctk.CTkFrame(card, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=16, pady=14)

        # Header: Complaint ID, Job Title, Status
        top = ctk.CTkFrame(content, fg_color="transparent")
        top.pack(fill="x")

        ctk.CTkLabel(top, text=f"Complaint #{c['complaint_id']} — Shift: {c['job_title']}", font=FONT_CARD_TITLE, text_color=COLOR_TITLE_TEXT).pack(side="left")

        status = c["status"]
        status_colors = {
            "submitted": COLOR_WARNING,
            "under_review": "#0284c7",
            "verified": COLOR_DANGER,
            "dismissed": COLOR_MUTED_TEXT[1],
        }
        status_lbl = ctk.CTkLabel(
            top,
            text=f" {status.upper()} ",
            font=FONT_BADGE,
            fg_color=status_colors.get(status, COLOR_SECONDARY),
            text_color="#ffffff",
            corner_radius=6,
        )
        status_lbl.pack(side="right")

        # Complainant and Accused Details
        parties = ctk.CTkFrame(content, fg_color="transparent")
        parties.pack(fill="x", pady=(6, 4))

        ctype_label = "NON-PAYMENT" if c["complaint_type"] == "non_payment" else "UNCONFIRMED RECEIPT"
        p_status = c.get("payment_status") or "unpaid"
        comp_txt = f"Complainant ({c['complainant_role'].capitalize()}): {c['complainant_name']} (📞 {c['complainant_phone']})"
        acc_txt = f"Accused ({c['accused_role'].capitalize()}): {c['accused_name']} (📞 {c['accused_phone']})"
        if c.get("accused_is_blacklisted", 0) == 1:
            acc_txt += " [BLACKLISTED]"
        if c.get("accused_is_suspended", 0) == 1:
            acc_txt += " [SUSPENDED]"

        ctk.CTkLabel(parties, text=comp_txt, font=FONT_BODY_BOLD, text_color="#38bdf8").pack(anchor="w")
        ctk.CTkLabel(parties, text=acc_txt, font=FONT_BODY_BOLD, text_color=COLOR_DANGER).pack(anchor="w", pady=(2, 0))

        # Job specs, Agreed payment & Application payment_status
        proof_status_txt = "Proof Attached" if c.get("payment_proof_path") else "No Payment Screenshot Uploaded"
        specs = f"Type: {ctype_label}  •  Payment Status: {p_status.upper()}  •  {proof_status_txt}  •  Pay: ₹{c['agreed_payment']:.0f}"
        ctk.CTkLabel(content, text=specs, font=FONT_SMALL, text_color=COLOR_MUTED_TEXT).pack(anchor="w", pady=(4, 6))

        # Statement box
        stmt_frame = ctk.CTkFrame(content, fg_color="#10192d", corner_radius=8, border_width=1, border_color=COLOR_BORDER)
        stmt_frame.pack(fill="x", pady=(0, 10))
        ctk.CTkLabel(
            stmt_frame,
            text=f"Statement: \"{c['details']}\"",
            font=FONT_SMALL,
            text_color=COLOR_BODY_TEXT,
            wraplength=720,
            justify="left",
        ).pack(anchor="w", padx=12, pady=10)

        # Admin Actions
        if status in ("submitted", "under_review"):
            act_row = ctk.CTkFrame(content, fg_color="transparent")
            act_row.pack(fill="x", pady=(2, 0))

            ctk.CTkButton(
                act_row,
                text="🔍 Review & View Evidence",
                font=FONT_SMALL_BOLD,
                width=210,
                height=36,
                fg_color=COLOR_PRIMARY,
                hover_color=COLOR_PRIMARY_HOVER,
                corner_radius=8,
                command=lambda comp=c: self._open_payment_dispute_review_modal(comp),
            ).pack(side="right")

        else:
            bot_resolved = ctk.CTkFrame(content, fg_color="transparent")
            bot_resolved.pack(fill="x", pady=(2, 0))

            if c.get("admin_notes"):
                ctk.CTkLabel(
                    bot_resolved,
                    text=f"Resolution Note: {c['admin_notes']} (Adjudicated: {c.get('reviewed_at', 'N/A')})",
                    font=FONT_SMALL_BOLD,
                    text_color=COLOR_PRIMARY,
                ).pack(side="left")

            ctk.CTkButton(
                bot_resolved,
                text="🖼️ View Evidence",
                font=FONT_SMALL_BOLD,
                width=130,
                height=30,
                fg_color=COLOR_BTN_SECONDARY_BG,
                hover_color=COLOR_BTN_SECONDARY_HOVER,
                border_width=1,
                border_color=COLOR_BTN_SECONDARY_BORDER,
                corner_radius=8,
                command=lambda comp=c: self.show_image_preview_modal(
                    title=f"Dispute #{comp['complaint_id']} Evidence",
                    image_path=comp.get("payment_proof_path"),
                    subtitle=f"Shift: {comp['job_title']}  •  Payment Status: {(comp.get('payment_status') or 'unpaid').upper()}",
                ),
            ).pack(side="right")

    def _open_payment_dispute_review_modal(self, c: Dict[str, Any]) -> None:
        """Opens bilateral Admin review modal with embedded payment screenshot evidence."""
        modal = self.show_modal(title=f"Review Payment Dispute #{c['complaint_id']}", width=680, height=680)
        modal.resizable(True, True)

        card = ctk.CTkFrame(modal, fg_color=COLOR_CARD, corner_radius=14, border_width=1, border_color=COLOR_BORDER)
        card.pack(fill="both", expand=True, padx=16, pady=16)

        btn_box = ctk.CTkFrame(card, fg_color="transparent")
        btn_box.pack(side="bottom", fill="x", padx=16, pady=(8, 14))

        content = ctk.CTkFrame(card, fg_color="transparent")
        content.pack(side="top", fill="both", expand=True, padx=16, pady=(14, 0))

        ctk.CTkLabel(
            content,
            text=f"Complaint #{c['complaint_id']} — {c['job_title']}",
            font=FONT_SECTION,
            text_color=COLOR_TITLE_TEXT,
        ).pack(anchor="w")

        p_status = (c.get("payment_status") or "unpaid").upper()
        ctk.CTkLabel(
            content,
            text=f"Payment Status: {p_status}  •  Agreed Pay: ₹{c['agreed_payment']:.0f}  •  Complainant: {c['complainant_name']} ({c['complainant_role']})",
            font=FONT_SMALL,
            text_color=COLOR_MUTED_TEXT,
        ).pack(anchor="w", pady=(2, 8))

        # Embedded Screenshot Evidence Viewer
        ev_frame = ctk.CTkFrame(content, fg_color="#0f172a", corner_radius=10, border_width=1, border_color=COLOR_BORDER, height=270)
        ev_frame.pack(fill="both", expand=True, pady=(0, 10))
        ev_frame.pack_propagate(False)

        ctk_img = self.load_proof_ctk_image(c.get("payment_proof_path"), max_size=(580, 250))
        if ctk_img is not None:
            ev_lbl = ctk.CTkLabel(ev_frame, text="", image=ctk_img)
            ev_lbl.image = ctk_img
            ev_lbl.place(relx=0.5, rely=0.5, anchor="center")
        else:
            ctk.CTkLabel(
                ev_frame,
                text="🖼️ No payment screenshot uploaded",
                font=FONT_BODY_BOLD,
                text_color=COLOR_WARNING,
            ).place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(content, text=f"Statement: \"{c['details']}\"", font=FONT_SMALL, text_color=COLOR_BODY_TEXT, wraplength=610, justify="left").pack(anchor="w", pady=(0, 8))

        notes_entry = ctk.CTkEntry(
            content,
            placeholder_text="Enter admin investigation notes...",
            height=36,
            font=FONT_SMALL,
            fg_color=COLOR_INPUT_BG,
            border_color="#334155",
            border_width=1,
            corner_radius=8,
        )
        notes_entry.pack(fill="x", pady=(0, 4))

        def adjudicate(decision: str, fault_party: Optional[str] = None) -> None:
            notes = notes_entry.get()
            modal.destroy()
            self._adjudicate_wage(c["complaint_id"], decision, notes, fault_party=fault_party)

        ctk.CTkButton(
            btn_box,
            text="Dismiss",
            font=FONT_SMALL_BOLD,
            width=90,
            height=36,
            fg_color=COLOR_BTN_SECONDARY_BG,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            corner_radius=8,
            command=lambda: adjudicate("dismissed"),
        ).pack(side="left")

        ctk.CTkButton(
            btn_box,
            text="Verify Against Employer (Blacklist)",
            font=FONT_SMALL_BOLD,
            width=215,
            height=36,
            fg_color=COLOR_DANGER,
            hover_color=COLOR_DANGER_HOVER,
            corner_radius=8,
            command=lambda: adjudicate("verified", "employer"),
        ).pack(side="right")

        ctk.CTkButton(
            btn_box,
            text="Verify Against Worker (Strike + Confirm Pay)",
            font=FONT_SMALL_BOLD,
            width=255,
            height=36,
            fg_color=COLOR_WARNING,
            hover_color=COLOR_WARNING_HOVER,
            text_color="#0f172a",
            corner_radius=8,
            command=lambda: adjudicate("verified", "worker"),
        ).pack(side="right", padx=(0, 8))

    def _adjudicate_wage(
        self,
        complaint_id: int,
        decision: str,
        notes: str,
        fault_party: Optional[str] = None,
    ) -> None:
        user = self.app.session.current_user
        if not user:
            return

        try:
            res = database.review_complaint(
                complaint_id=complaint_id,
                new_status=decision,
                admin_id=user["user_id"],
                admin_notes=notes,
                fault_party=fault_party,
            )
            msg = f"Payment dispute #{complaint_id} marked as '{decision}'."
            if res.get("employer_blacklisted"):
                msg += "\n⚠️ Employer was PERMANENTLY BLACKLISTED due to verified non-payment / invalid proof!"
            if res.get("strike_issued"):
                msg += f"\n⚠️ Strike issued to worker (Active strikes: {res['active_strikes']})."
            if res.get("payment_confirmed"):
                msg += "\n✓ Application payment status updated to 'confirmed'."
            if res.get("worker_suspended"):
                msg += "\n⚠️ Worker accumulated >= 3 strikes and has been AUTOMATICALLY SUSPENDED."

            self.show_alert("Dispute Adjudicated", msg)
            self.refresh_all()
        except ValueError as e:
            self.show_alert("Error", str(e), is_error=True)

    # ==========================================================================
    # TAB 2: NO-SHOW DISPUTES REVIEW
    # ==========================================================================
    def _build_noshow_disputes_tab(self) -> None:
        tab = self.tab_noshow

        top = ctk.CTkFrame(tab, fg_color="transparent")
        top.pack(fill="x", padx=8, pady=(6, 10))

        ctk.CTkLabel(
            top,
            text="Employer No-Show Claims: Verifying a complaint issues a strike. 3 strikes result in automatic worker suspension.",
            font=FONT_BODY,
            text_color=COLOR_MUTED_TEXT,
        ).pack(side="left")

        ctk.CTkButton(
            top,
            text="🔄 Refresh",
            width=90,
            height=32,
            font=FONT_SMALL_BOLD,
            fg_color=COLOR_BTN_SECONDARY_BG,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            corner_radius=8,
            command=self.refresh_noshow_disputes,
        ).pack(side="right")

        self.noshow_scroll = ctk.CTkScrollableFrame(
            tab,
            fg_color="transparent",
            scrollbar_button_color="#1e293b",
            scrollbar_button_hover_color="#334155",
        )
        self.noshow_scroll.pack(fill="both", expand=True, padx=2, pady=2)

        self.refresh_noshow_disputes()

    def refresh_noshow_disputes(self) -> None:
        for w in self.noshow_scroll.winfo_children():
            w.destroy()

        complaints = database.get_all_complaints(complaint_type="no_show")

        if not complaints:
            self.create_empty_state(
                self.noshow_scroll,
                title="No Attendance Disputes",
                subtitle="No attendance no-show disputes currently filed in the system.",
                icon="🛡️",
            )
            return

        for c in complaints:
            self._render_noshow_complaint_card(c)

    def _render_noshow_complaint_card(self, c: Dict[str, Any]) -> None:
        card = ctk.CTkFrame(
            self.noshow_scroll,
            fg_color=COLOR_CARD_ALT,
            corner_radius=12,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        card.pack(fill="x", padx=6, pady=6)

        content = ctk.CTkFrame(card, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=16, pady=14)

        top = ctk.CTkFrame(content, fg_color="transparent")
        top.pack(fill="x")

        ctk.CTkLabel(top, text=f"Complaint #{c['complaint_id']} — Shift: {c['job_title']}", font=FONT_CARD_TITLE, text_color=COLOR_TITLE_TEXT).pack(side="left")

        status = c["status"]
        status_colors = {
            "submitted": COLOR_WARNING,
            "under_review": "#0284c7",
            "verified": COLOR_SUCCESS,
            "dismissed": COLOR_MUTED_TEXT[1],
        }
        status_lbl = ctk.CTkLabel(
            top,
            text=f" {status.upper()} ",
            font=FONT_BADGE,
            fg_color=status_colors.get(status, COLOR_SECONDARY),
            text_color="#ffffff",
            corner_radius=6,
        )
        status_lbl.pack(side="right")

        parties = ctk.CTkFrame(content, fg_color="transparent")
        parties.pack(fill="x", pady=(6, 4))

        comp_txt = f"Employer (Claimant): {c['complainant_name']} (📞 {c['complainant_phone']})"
        acc_txt = f"Worker (Accused): {c['accused_name']} (📞 {c['accused_phone']})"
        if c.get("accused_is_suspended", 0) == 1:
            acc_txt += " [SUSPENDED]"

        ctk.CTkLabel(parties, text=comp_txt, font=FONT_BODY_BOLD, text_color="#38bdf8").pack(anchor="w")
        ctk.CTkLabel(parties, text=acc_txt, font=FONT_BODY_BOLD, text_color=COLOR_DANGER).pack(anchor="w", pady=(2, 0))

        # Statement
        stmt_frame = ctk.CTkFrame(content, fg_color="#10192d", corner_radius=8, border_width=1, border_color=COLOR_BORDER)
        stmt_frame.pack(fill="x", pady=(4, 10))
        ctk.CTkLabel(
            stmt_frame,
            text=f"Employer Statement: \"{c['details']}\"",
            font=FONT_SMALL,
            text_color=COLOR_BODY_TEXT,
            wraplength=720,
            justify="left",
        ).pack(anchor="w", padx=12, pady=10)

        # Action Buttons
        if status in ("submitted", "under_review"):
            notes_frame = ctk.CTkFrame(content, fg_color="transparent")
            notes_frame.pack(fill="x", pady=(2, 0))

            notes_entry = ctk.CTkEntry(
                notes_frame,
                placeholder_text="Enter admin investigation notes...",
                height=36,
                font=FONT_SMALL,
                fg_color=COLOR_INPUT_BG,
                border_color="#334155",
                border_width=1,
                corner_radius=8,
            )
            notes_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

            ctk.CTkButton(
                notes_frame,
                text="Dismiss",
                font=FONT_SMALL_BOLD,
                width=90,
                height=36,
                fg_color=COLOR_BTN_SECONDARY_BG,
                hover_color=COLOR_BTN_SECONDARY_HOVER,
                border_width=1,
                border_color=COLOR_BTN_SECONDARY_BORDER,
                corner_radius=8,
                command=lambda cid=c["complaint_id"], ne=notes_entry: self._adjudicate_noshow(cid, "dismissed", ne.get()),
            ).pack(side="left", padx=4)

            ctk.CTkButton(
                notes_frame,
                text="Verify & Issue Strike",
                font=FONT_SMALL_BOLD,
                width=170,
                height=36,
                fg_color=COLOR_DANGER,
                hover_color=COLOR_DANGER_HOVER,
                corner_radius=8,
                command=lambda cid=c["complaint_id"], ne=notes_entry: self._adjudicate_noshow(cid, "verified", ne.get()),
            ).pack(side="left", padx=4)

        else:
            if c.get("admin_notes"):
                ctk.CTkLabel(
                    content,
                    text=f"Resolution: {c['admin_notes']} (Reviewed: {c.get('reviewed_at', 'N/A')})",
                    font=FONT_SMALL_BOLD,
                    text_color=COLOR_PRIMARY,
                ).pack(anchor="w", pady=(2, 0))

    def _adjudicate_noshow(self, complaint_id: int, decision: str, notes: str) -> None:
        user = self.app.session.current_user
        if not user:
            return

        try:
            res = database.review_complaint(
                complaint_id=complaint_id,
                new_status=decision,
                admin_id=user["user_id"],
                admin_notes=notes,
            )
            msg = f"No-show dispute #{complaint_id} marked as '{decision}'."
            if res.get("strike_issued"):
                msg += f"\nStrike issued against worker! Worker now has {res['active_strikes']} active strike(s)."
            if res.get("worker_suspended"):
                msg += "\n⚠️ Worker accumulated >= 3 strikes and has been AUTOMATICALLY SUSPENDED from applying for jobs."

            self.show_alert("Dispute Adjudicated", msg)
            self.refresh_all()
        except ValueError as e:
            self.show_alert("Error", str(e), is_error=True)

    # ==========================================================================
    # TAB 3: STRIKES & SANCTIONS CONSOLE
    # ==========================================================================
    def _build_strikes_tab(self) -> None:
        tab = self.tab_strikes

        top = ctk.CTkFrame(tab, fg_color="transparent")
        top.pack(fill="x", padx=8, pady=(6, 10))

        ctk.CTkLabel(
            top,
            text="Worker Strikes Management: Admins can reverse strikes. If active strikes drop below 3, suspension clears automatically.",
            font=FONT_BODY,
            text_color=COLOR_MUTED_TEXT,
        ).pack(side="left")

        ctk.CTkButton(
            top,
            text="🔄 Refresh",
            width=90,
            height=32,
            font=FONT_SMALL_BOLD,
            fg_color=COLOR_BTN_SECONDARY_BG,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            corner_radius=8,
            command=self.refresh_strikes,
        ).pack(side="right")

        self.strikes_scroll = ctk.CTkScrollableFrame(
            tab,
            fg_color="transparent",
            scrollbar_button_color="#1e293b",
            scrollbar_button_hover_color="#334155",
        )
        self.strikes_scroll.pack(fill="both", expand=True, padx=2, pady=2)

        self.refresh_strikes()

    def refresh_strikes(self) -> None:
        for w in self.strikes_scroll.winfo_children():
            w.destroy()

        strikes = database.get_all_strikes()

        if not strikes:
            self.create_empty_state(
                self.strikes_scroll,
                title="No Strikes Recorded",
                subtitle="Zero strikes have been recorded in the platform.",
                icon="⚡",
            )
            return

        for st in strikes:
            self._render_strike_card(st)

    def _render_strike_card(self, st: Dict[str, Any]) -> None:
        card = ctk.CTkFrame(
            self.strikes_scroll,
            fg_color=COLOR_CARD_ALT,
            corner_radius=12,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        card.pack(fill="x", padx=6, pady=6)

        box = ctk.CTkFrame(card, fg_color="transparent")
        box.pack(fill="both", expand=True, padx=16, pady=12)

        top = ctk.CTkFrame(box, fg_color="transparent")
        top.pack(fill="x")

        is_active = st["is_active"] == 1
        status_text = "ACTIVE STRIKE" if is_active else "REVERSED"
        status_color = COLOR_DANGER if is_active else COLOR_MUTED_TEXT[1]

        title_text = f"Strike #{st['strike_id']} — Worker: {st['worker_name']} (📞 {st['worker_phone']})"
        ctk.CTkLabel(top, text=title_text, font=FONT_BODY_BOLD, text_color=COLOR_TITLE_TEXT).pack(side="left")

        ctk.CTkLabel(
            top,
            text=f" {status_text} ",
            font=FONT_BADGE,
            fg_color=status_color,
            text_color="#ffffff",
            corner_radius=6,
        ) .pack(side="right")

        # Details
        info = f"Shift: {st['job_title']}  •  Reason: {st['reason']}  •  Issued: {st['issued_at']}"
        ctk.CTkLabel(box, text=info, font=FONT_SMALL, text_color=COLOR_MUTED_TEXT).pack(anchor="w", pady=(4, 6))

        # Reversal Action
        if is_active:
            bot = ctk.CTkFrame(box, fg_color="transparent")
            bot.pack(fill="x", pady=(4, 0))

            susp_status = "⚠️ Worker is currently SUSPENDED" if st.get("worker_is_suspended", 0) == 1 else "Worker is Active"
            ctk.CTkLabel(bot, text=susp_status, font=FONT_SMALL_BOLD, text_color=COLOR_DANGER if st.get("worker_is_suspended", 0) == 1 else COLOR_SUCCESS).pack(side="left")

            ctk.CTkButton(
                bot,
                text="Reverse Strike",
                font=FONT_SMALL_BOLD,
                width=120,
                height=32,
                fg_color=COLOR_PRIMARY,
                hover_color=COLOR_PRIMARY_HOVER,
                corner_radius=8,
                command=lambda sid=st["strike_id"]: self._handle_reverse_strike(sid),
            ).pack(side="right")

    def _handle_reverse_strike(self, strike_id: int) -> None:
        user = self.app.session.current_user
        if not user:
            return

        try:
            res = database.reverse_strike(strike_id, admin_id=user["user_id"])
            msg = f"Strike #{strike_id} was successfully reversed."
            msg += f"\nWorker's remaining active strikes: {res['remaining_active_strikes']}."
            if res.get("suspension_cleared"):
                msg += "\n🎉 Worker suspension was AUTOMATICALLY CLEARED (Active strikes < 3)."

            self.show_alert("Strike Reversed", msg)
            self.refresh_all()
        except ValueError as e:
            self.show_alert("Error", str(e), is_error=True)

    # ==========================================================================
    # TAB 4: USER DIRECTORY
    # ==========================================================================
    def _build_users_tab(self) -> None:
        tab = self.tab_users

        top = ctk.CTkFrame(tab, fg_color="transparent")
        top.pack(fill="x", padx=8, pady=(6, 10))

        ctk.CTkLabel(
            top,
            text="Complete Platform User Directory and Account Verification Status.",
            font=FONT_BODY,
            text_color=COLOR_MUTED_TEXT,
        ).pack(side="left")

        ctk.CTkButton(
            top,
            text="🔄 Refresh",
            width=90,
            height=32,
            font=FONT_SMALL_BOLD,
            fg_color=COLOR_BTN_SECONDARY_BG,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            corner_radius=8,
            command=self.refresh_users,
        ).pack(side="right")

        self.users_scroll = ctk.CTkScrollableFrame(
            tab,
            fg_color="transparent",
            scrollbar_button_color="#1e293b",
            scrollbar_button_hover_color="#334155",
        )
        self.users_scroll.pack(fill="both", expand=True, padx=2, pady=2)

        self.refresh_users()

    def refresh_users(self) -> None:
        for w in self.users_scroll.winfo_children():
            w.destroy()

        users = database.get_all_users()

        for u in users:
            self._render_user_row(u)

    def _render_user_row(self, u: Dict[str, Any]) -> None:
        row = ctk.CTkFrame(
            self.users_scroll,
            fg_color=COLOR_CARD_ALT,
            corner_radius=10,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        row.pack(fill="x", padx=6, pady=4)
        row.pack(fill="x", padx=6, pady=4)

        inner = ctk.CTkFrame(row, fg_color="transparent")
        inner.pack(fill="x", padx=14, pady=10)

        left = ctk.CTkFrame(inner, fg_color="transparent")
        left.pack(side="left")

        name_box = ctk.CTkFrame(left, fg_color="transparent")
        name_box.pack(anchor="w")

        ctk.CTkLabel(name_box, text=f"{u['name']}", font=FONT_BODY_BOLD, text_color=COLOR_TITLE_TEXT).pack(side="left")
        ctk.CTkLabel(name_box, text=f" (📞 {u['phone']})", font=FONT_SMALL, text_color=COLOR_MUTED_TEXT).pack(side="left")

        meta = f"Role: {u['role'].capitalize()}  •  📍 {u['locality']}, {u['district']}  •  Joined: {u['created_at']}"
        ctk.CTkLabel(left, text=meta, font=FONT_SMALL, text_color=COLOR_MUTED_TEXT).pack(anchor="w", pady=(2, 0))

        right = ctk.CTkFrame(inner, fg_color="transparent")
        right.pack(side="right")

        if u.get("is_blacklisted", 0) == 1:
            ctk.CTkLabel(right, text=" BLACKLISTED ", font=FONT_BADGE, fg_color=COLOR_DANGER, text_color="#ffffff", corner_radius=6).pack(side="left", padx=4)

        if u.get("is_suspended", 0) == 1:
            ctk.CTkLabel(right, text=" SUSPENDED ", font=FONT_BADGE, fg_color=COLOR_DANGER, text_color="#ffffff", corner_radius=6).pack(side="left", padx=4)

        if u.get("is_blacklisted", 0) == 0 and u.get("is_suspended", 0) == 0:
            ctk.CTkLabel(right, text=" ACTIVE ", font=FONT_BADGE, fg_color=COLOR_SUCCESS, text_color="#ffffff", corner_radius=6).pack(side="left", padx=4)


if __name__ == "__main__":
    from main import main
    main()
