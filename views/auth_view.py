"""
Authentication View for Local Hire.
Features a polished dual-pane split hero layout, Kerala locality selectors,
and one-click demo credentials.
"""

import os
import sys
from typing import Any, List, Optional
import customtkinter as ctk
from PIL import Image

# Ensure project root directory is on sys.path so direct file execution works
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from coordinates import DISTRICTS, LOCALITIES_BY_DISTRICT
from views.base_view import (
    BaseView,
    COLOR_BG,
    COLOR_CARD,
    COLOR_CARD_ALT,
    COLOR_CARD_HOVER,
    COLOR_BORDER,
    COLOR_BORDER_LIGHT,
    COLOR_INPUT_BG,
    COLOR_PRIMARY,
    COLOR_PRIMARY_HOVER,
    COLOR_SECONDARY,
    COLOR_SECONDARY_HOVER,
    COLOR_SUCCESS,
    COLOR_SUCCESS_HOVER,
    COLOR_WARNING,
    COLOR_DANGER,
    COLOR_TITLE_TEXT,
    COLOR_BODY_TEXT,
    COLOR_MUTED_TEXT,
    FONT_HERO,
    FONT_TITLE,
    FONT_SECTION,
    FONT_CARD_TITLE,
    FONT_BODY,
    FONT_BODY_BOLD,
    FONT_SMALL,
    FONT_SMALL_BOLD,
    FONT_BADGE,
)


class AuthView(BaseView):
    """Modern authentication view with dual-pane split hero presentation."""

    def __init__(self, master: Any, app: Any, **kwargs: Any) -> None:
        super().__init__(master, app, **kwargs)
        self.pack(fill="both", expand=True)

        self._build_ui()

    def _build_ui(self) -> None:
        """Constructs split hero layout: Left Hero Banner / Right Auth Card."""
        # Outer wrapper centering the card on canvas
        wrapper = ctk.CTkFrame(self, fg_color="transparent")
        wrapper.pack(expand=True, fill="both", padx=24, pady=24)

        # Centered container for split view
        container = ctk.CTkFrame(
            wrapper,
            fg_color=COLOR_CARD,
            corner_radius=18,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        container.place(relx=0.5, rely=0.5, anchor="center")

        # ======================================================================
        # LEFT PANEL: MODERN HERO BANNER (With Image & Highlights)
        # ======================================================================
        left_hero = ctk.CTkFrame(
            container,
            fg_color="#0b0f19",
            corner_radius=18,
            width=440,
            height=660,
        )
        left_hero.pack(side="left", fill="both", expand=True)
        left_hero.pack_propagate(False)

        # Attempt to load assets/auth_bg.png
        bg_path = os.path.join(PROJECT_ROOT, "assets", "auth_bg.png")
        self.hero_bg_image: Optional[ctk.CTkImage] = None
        if os.path.exists(bg_path):
            try:
                pil_img = Image.open(bg_path)
                self.hero_bg_image = ctk.CTkImage(
                    light_image=pil_img,
                    dark_image=pil_img,
                    size=(440, 660),
                )
            except Exception:
                self.hero_bg_image = None

        if self.hero_bg_image:
            bg_label = ctk.CTkLabel(left_hero, text="", image=self.hero_bg_image)
            bg_label.place(x=0, y=0, relwidth=1, relheight=1)

        # Content overlay on hero
        hero_overlay = ctk.CTkFrame(left_hero, fg_color="transparent")
        hero_overlay.pack(fill="both", expand=True, padx=34, pady=34)

        # Category Chip
        chip_frame = ctk.CTkFrame(hero_overlay, fg_color="transparent")
        chip_frame.pack(anchor="w", pady=(0, 10))

        ctk.CTkLabel(
            chip_frame,
            text=" KERALA MICRO-JOBS ",
            font=FONT_BADGE,
            fg_color=COLOR_PRIMARY,
            text_color="#ffffff",
            corner_radius=6,
        ).pack(side="left")

        # Brand Title (no emoji)
        ctk.CTkLabel(
            hero_overlay,
            text="Local Hire",
            font=("Segoe UI", 34, "bold"),
            text_color="#ffffff",
        ).pack(anchor="w")

        # Subtitle / Tagline
        ctk.CTkLabel(
            hero_overlay,
            text="Direct Local Micro-Employment & Bilateral Protection System",
            font=("Segoe UI", 13),
            text_color="#cbd5e1",
            wraplength=360,
            justify="left",
        ).pack(anchor="w", pady=(6, 18))

        # Thin accent rule
        rule = ctk.CTkFrame(hero_overlay, height=1, fg_color="#1e293b")
        rule.pack(fill="x", pady=(0, 20))

        # Feature Highlights Cards
        highlights = [
            ("Verified Proximity Matching", "Accurate Haversine distance calculations between jobs and workers", "#38bdf8"),
            ("Bilateral Protection", "Enforced strikes for worker no-shows, blacklisting for wage non-payment", "#f87171"),
            ("Direct Shift Payouts", "Agreed wages paid in full with zero intermediary commission fees", "#34d399"),
            ("5-Star Verified Ratings", "Workers build transparent community reputations with verified shift reviews", "#fbbf24"),
        ]

        for h_title, h_sub, h_accent in highlights:
            h_card = ctk.CTkFrame(hero_overlay, fg_color=("#10192d", "#0e1526"), corner_radius=8, border_width=1, border_color="#1e293b")
            h_card.pack(fill="x", pady=(0, 10))

            h_inner = ctk.CTkFrame(h_card, fg_color="transparent")
            h_inner.pack(fill="both", expand=True, padx=12, pady=8)

            top_h = ctk.CTkFrame(h_inner, fg_color="transparent")
            top_h.pack(anchor="w")

            # Colored accent indicator dot
            ctk.CTkLabel(top_h, text="●", font=("Segoe UI", 10), text_color=h_accent).pack(side="left", padx=(0, 6))
            ctk.CTkLabel(top_h, text=h_title, font=("Segoe UI", 12, "bold"), text_color="#f8fafc").pack(side="left")

            ctk.CTkLabel(
                h_inner,
                text=h_sub,
                font=("Segoe UI", 11),
                text_color="#94a3b8",
                wraplength=340,
                justify="left",
            ).pack(anchor="w", padx=(14, 0), pady=(2, 0))

        # District Badges at bottom
        dist_box = ctk.CTkFrame(hero_overlay, fg_color="transparent")
        dist_box.pack(side="bottom", fill="x", pady=(10, 0))

        ctk.CTkLabel(
            dist_box,
            text="OPERATIONAL KERALA DISTRICTS",
            font=("Segoe UI", 10, "bold"),
            text_color="#64748b",
        ).pack(anchor="w", pady=(0, 6))

        badges_row = ctk.CTkFrame(dist_box, fg_color="transparent")
        badges_row.pack(anchor="w")

        for dist_name in ["Kollam", "Ernakulam", "Thiruvananthapuram"]:
            badge = ctk.CTkLabel(
                badges_row,
                text=f"  {dist_name}  ",
                font=("Segoe UI", 10, "bold"),
                fg_color="#162032",
                text_color="#38bdf8",
                corner_radius=6,
            )
            badge.pack(side="left", padx=(0, 6))

        # ======================================================================
        # RIGHT PANEL: AUTH CARD (Sign In & Register Tabs)
        # ======================================================================
        right_panel = ctk.CTkFrame(container, fg_color="transparent", width=480)
        right_panel.pack(side="right", fill="both", expand=True, padx=22, pady=20)

        # Tabview for Login vs Register
        self.tabview = ctk.CTkTabview(
            right_panel,
            width=460,
            segmented_button_selected_color=COLOR_PRIMARY,
            segmented_button_selected_hover_color=COLOR_PRIMARY_HOVER,
            segmented_button_unselected_color=COLOR_CARD_ALT,
            segmented_button_unselected_hover_color=COLOR_CARD_HOVER,
        )
        self.tabview.pack(padx=6, pady=6, fill="both", expand=True)

        self.tab_login = self.tabview.add("  Sign In  ")
        self.tab_register = self.tabview.add("  Create Account  ")

        self._build_login_tab()
        self._build_register_tab()

    # ==========================================================================
    # LOGIN TAB
    # ==========================================================================
    def _build_login_tab(self) -> None:
        tab = self.tab_login

        lbl = ctk.CTkLabel(tab, text="Welcome Back", font=FONT_SECTION, text_color=COLOR_TITLE_TEXT)
        lbl.pack(anchor="w", pady=(8, 2))

        sub = ctk.CTkLabel(
            tab,
            text="Sign in using your 10-digit registered phone number.",
            font=FONT_SMALL,
            text_color=COLOR_MUTED_TEXT,
        )
        sub.pack(anchor="w", pady=(0, 14))

        # Phone field
        ctk.CTkLabel(tab, text="Phone Number", font=FONT_BODY_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w")
        self.login_phone_entry = ctk.CTkEntry(
            tab,
            placeholder_text="e.g. 9876543210",
            height=40,
            font=FONT_BODY,
            fg_color=COLOR_INPUT_BG,
            border_color=COLOR_BORDER,
            corner_radius=8,
        )
        self.login_phone_entry.pack(fill="x", pady=(4, 12))

        # Password field
        ctk.CTkLabel(tab, text="Password", font=FONT_BODY_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w")
        self.login_pass_entry = ctk.CTkEntry(
            tab,
            placeholder_text="••••••••",
            show="*",
            height=40,
            font=FONT_BODY,
            fg_color=COLOR_INPUT_BG,
            border_color=COLOR_BORDER,
            corner_radius=8,
        )
        self.login_pass_entry.pack(fill="x", pady=(4, 8))

        # Status / Error Label
        self.login_msg_lbl = ctk.CTkLabel(tab, text="", font=FONT_SMALL_BOLD, text_color=COLOR_DANGER)
        self.login_msg_lbl.pack(pady=(2, 6))

        # Login Button
        self.btn_signin = ctk.CTkButton(
            tab,
            text="Sign In to Local Hire",
            font=FONT_BODY_BOLD,
            height=44,
            fg_color=COLOR_PRIMARY,
            hover_color=COLOR_PRIMARY_HOVER,
            corner_radius=8,
            command=self._handle_login,
        )
        self.btn_signin.pack(fill="x", pady=(4, 16))

        # Quick Test / Demo Accounts Pre-fill
        sep_frame = ctk.CTkFrame(tab, fg_color="transparent")
        sep_frame.pack(fill="x", pady=(8, 4))
        ctk.CTkLabel(sep_frame, text="Quick Fill Demo Accounts:", font=FONT_SMALL_BOLD, text_color=COLOR_MUTED_TEXT).pack(anchor="w")

        btn_box = ctk.CTkFrame(tab, fg_color="transparent")
        btn_box.pack(fill="x", pady=(4, 8))

        admin_demo = ctk.CTkButton(
            btn_box,
            text="Admin (Demo)",
            font=FONT_SMALL_BOLD,
            height=32,
            fg_color="#581c87",
            hover_color="#4c1d95",
            corner_radius=6,
            command=lambda: self._prefill_login("0000000000", "admin123"),
        )
        admin_demo.pack(side="left", expand=True, fill="x", padx=(0, 4))

        emp_demo = ctk.CTkButton(
            btn_box,
            text="Employer (Demo)",
            font=FONT_SMALL_BOLD,
            height=32,
            fg_color="#0369a1",
            hover_color="#0284c7",
            corner_radius=6,
            command=lambda: self._prefill_login("9876543210", "pass123"),
        )
        emp_demo.pack(side="left", expand=True, fill="x", padx=4)

        worker_demo = ctk.CTkButton(
            btn_box,
            text="Worker (Demo)",
            font=FONT_SMALL_BOLD,
            height=32,
            fg_color="#047857",
            hover_color="#059669",
            corner_radius=6,
            command=lambda: self._prefill_login("9123456789", "pass123"),
        )
        worker_demo.pack(side="left", expand=True, fill="x", padx=(4, 0))

    def _prefill_login(self, phone: str, pwd: str) -> None:
        self.login_phone_entry.delete(0, "end")
        self.login_phone_entry.insert(0, phone)
        self.login_pass_entry.delete(0, "end")
        self.login_pass_entry.insert(0, pwd)
        self.login_msg_lbl.configure(text=f"Loaded credentials for {phone}", text_color=COLOR_MUTED_TEXT)

    def _handle_login(self) -> None:
        phone = self.login_phone_entry.get().strip()
        pwd = self.login_pass_entry.get().strip()

        ok, msg = self.app.session.login(phone, pwd)
        if ok:
            self.login_msg_lbl.configure(text=msg, text_color=COLOR_SUCCESS)
            self.app.on_login_success()
        else:
            self.login_msg_lbl.configure(text=msg, text_color=COLOR_DANGER)

    # ==========================================================================
    # REGISTER TAB
    # ==========================================================================
    def _build_register_tab(self) -> None:
        tab = self.tab_register

        # Full Name
        ctk.CTkLabel(tab, text="Full Name / Business Name", font=FONT_BODY_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w", pady=(2, 2))
        self.reg_name_entry = ctk.CTkEntry(
            tab,
            placeholder_text="e.g. Rahul Sharma or Metro Cafe",
            height=36,
            font=FONT_BODY,
            fg_color=COLOR_INPUT_BG,
            border_color=COLOR_BORDER,
            corner_radius=8,
        )
        self.reg_name_entry.pack(fill="x", pady=(0, 6))

        # Phone
        ctk.CTkLabel(tab, text="Phone Number (10 digits)", font=FONT_BODY_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w", pady=(0, 2))
        self.reg_phone_entry = ctk.CTkEntry(
            tab,
            placeholder_text="e.g. 9845012345",
            height=36,
            font=FONT_BODY,
            fg_color=COLOR_INPUT_BG,
            border_color=COLOR_BORDER,
            corner_radius=8,
        )
        self.reg_phone_entry.pack(fill="x", pady=(0, 6))

        # Role Selector
        ctk.CTkLabel(tab, text="Account Type", font=FONT_BODY_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w", pady=(0, 2))
        self.reg_role_var = ctk.StringVar(value="worker")
        self.reg_role_seg = ctk.CTkSegmentedButton(
            tab,
            values=["worker", "employer"],
            variable=self.reg_role_var,
            font=FONT_BODY_BOLD,
            selected_color=COLOR_PRIMARY,
            selected_hover_color=COLOR_PRIMARY_HOVER,
            unselected_color=COLOR_CARD_ALT,
            unselected_hover_color=COLOR_CARD_HOVER,
            corner_radius=8,
            height=36,
        )
        self.reg_role_seg.pack(fill="x", pady=(0, 6))

        # District and Locality Row
        geo_box = ctk.CTkFrame(tab, fg_color="transparent")
        geo_box.pack(fill="x", pady=(0, 6))

        # District
        dist_frame = ctk.CTkFrame(geo_box, fg_color="transparent")
        dist_frame.pack(side="left", fill="x", expand=True, padx=(0, 6))
        ctk.CTkLabel(dist_frame, text="District", font=FONT_BODY_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w", pady=(0, 2))
        self.reg_district_menu = ctk.CTkOptionMenu(
            dist_frame,
            values=DISTRICTS,
            command=self._on_district_changed,
            font=FONT_BODY,
            fg_color=COLOR_INPUT_BG,
            button_color=COLOR_PRIMARY,
            button_hover_color=COLOR_PRIMARY_HOVER,
            corner_radius=8,
            height=36,
        )
        self.reg_district_menu.pack(fill="x")
        self.reg_district_menu.set(DISTRICTS[0])

        # Locality
        loc_frame = ctk.CTkFrame(geo_box, fg_color="transparent")
        loc_frame.pack(side="left", fill="x", expand=True, padx=(6, 0))
        ctk.CTkLabel(loc_frame, text="Locality", font=FONT_BODY_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w", pady=(0, 2))
        initial_localities = LOCALITIES_BY_DISTRICT[DISTRICTS[0]]
        self.reg_locality_menu = ctk.CTkOptionMenu(
            loc_frame,
            values=initial_localities,
            font=FONT_BODY,
            fg_color=COLOR_INPUT_BG,
            button_color=COLOR_PRIMARY,
            button_hover_color=COLOR_PRIMARY_HOVER,
            corner_radius=8,
            height=36,
        )
        self.reg_locality_menu.pack(fill="x")
        self.reg_locality_menu.set(initial_localities[0])

        # Password
        ctk.CTkLabel(tab, text="Password (min 6 characters)", font=FONT_BODY_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w", pady=(0, 2))
        self.reg_pass_entry = ctk.CTkEntry(
            tab,
            placeholder_text="••••••••",
            show="*",
            height=36,
            font=FONT_BODY,
            fg_color=COLOR_INPUT_BG,
            border_color=COLOR_BORDER,
            corner_radius=8,
        )
        self.reg_pass_entry.pack(fill="x", pady=(0, 6))

        # Confirm Password
        ctk.CTkLabel(tab, text="Confirm Password", font=FONT_BODY_BOLD, text_color=COLOR_TITLE_TEXT).pack(anchor="w", pady=(0, 2))
        self.reg_pass_confirm_entry = ctk.CTkEntry(
            tab,
            placeholder_text="••••••••",
            show="*",
            height=36,
            font=FONT_BODY,
            fg_color=COLOR_INPUT_BG,
            border_color=COLOR_BORDER,
            corner_radius=8,
        )
        self.reg_pass_confirm_entry.pack(fill="x", pady=(0, 6))

        # Message Label
        self.reg_msg_lbl = ctk.CTkLabel(tab, text="", font=FONT_SMALL_BOLD, text_color=COLOR_DANGER)
        self.reg_msg_lbl.pack(pady=(2, 4))

        # Register Button
        self.btn_register = ctk.CTkButton(
            tab,
            text="Create Account",
            font=FONT_BODY_BOLD,
            height=42,
            fg_color=COLOR_PRIMARY,
            hover_color=COLOR_PRIMARY_HOVER,
            corner_radius=8,
            command=self._handle_register,
        )
        self.btn_register.pack(fill="x", pady=(2, 6))

    def _on_district_changed(self, selected_district: str) -> None:
        """Dynamically populates localities dropdown based on selected district."""
        localities = LOCALITIES_BY_DISTRICT.get(selected_district, [])
        self.reg_locality_menu.configure(values=localities)
        if localities:
            self.reg_locality_menu.set(localities[0])

    def _handle_register(self) -> None:
        name = self.reg_name_entry.get().strip()
        phone = self.reg_phone_entry.get().strip()
        role = self.reg_role_var.get().strip()
        district = self.reg_district_menu.get().strip()
        locality = self.reg_locality_menu.get().strip()
        pwd = self.reg_pass_entry.get().strip()
        confirm_pwd = self.reg_pass_confirm_entry.get().strip()

        if pwd != confirm_pwd:
            self.reg_msg_lbl.configure(text="Passwords do not match.", text_color=COLOR_DANGER)
            return

        ok, msg = self.app.session.register(
            name=name,
            phone=phone,
            password=pwd,
            role=role,
            district=district,
            locality=locality,
        )

        if ok:
            self.reg_msg_lbl.configure(text=msg, text_color=COLOR_SUCCESS)
            # Switch to Sign In tab and pre-fill phone
            self.tabview.set("  Sign In  ")
            self.login_phone_entry.delete(0, "end")
            self.login_phone_entry.insert(0, phone)
            self.login_pass_entry.delete(0, "end")
            self.login_msg_lbl.configure(text="Account created! Please enter your password to sign in.", text_color=COLOR_SUCCESS)
        else:
            self.reg_msg_lbl.configure(text=msg, text_color=COLOR_DANGER)


if __name__ == "__main__":
    from main import main
    main()
