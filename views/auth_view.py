"""
Authentication View for Local Hire.
Features a zero-stutter instant-switch card architecture using stacked grid frames,
minimalist single-column presentation, and one-click demo credentials.
"""

import os
import sys
from typing import Any
import customtkinter as ctk

# Ensure project root directory is on sys.path so direct file execution works
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from coordinates import DISTRICTS, LOCALITIES_BY_DISTRICT, get_coordinates_for_locality
from views.base_view import (
    BaseView,
    COLOR_SUCCESS,
    COLOR_DANGER,
    COLOR_MUTED_TEXT,
    FONT_BODY,
    FONT_SMALL,
    FONT_SMALL_BOLD,
)


class _TabviewCompat:
    """Compatibility adapter for tests or legacy callers expecting self.tabview.set(...)."""

    def __init__(self, auth_view: "AuthView") -> None:
        self.auth_view = auth_view

    def set(self, tab_name: str) -> None:
        if "Register" in tab_name or "Create" in tab_name:
            self.auth_view.show_signup()
        else:
            self.auth_view.show_signin()


class AuthView(BaseView):
    """Clean, centered, zero-stutter authentication interface using pre-built stacked frames."""

    def __init__(self, master: Any, app: Any, **kwargs: Any) -> None:
        super().__init__(master, app, **kwargs)
        self.pack(fill="both", expand=True)

        # Legacy compatibility helper
        self.tabview = _TabviewCompat(self)

        self._build_ui()

    def _build_ui(self) -> None:
        """Constructs a fixed-dimension card containing pre-built, stacked Sign In and Sign Up frames."""
        # Deep obsidian canvas background
        self.wrapper = ctk.CTkFrame(self, fg_color="#0b0f19")
        self.wrapper.pack(fill="both", expand=True)

        # Centered Fixed-Dimension Auth Card (420x540)
        self.card = ctk.CTkFrame(
            self.wrapper,
            width=420,
            height=540,
            corner_radius=16,
            fg_color="#111827",
            border_width=1,
            border_color="#1e293b",
        )
        self.card.place(relx=0.5, rely=0.5, anchor="center")
        self.card.pack_propagate(False)
        self.card.grid_propagate(False)

        # Stacked grid cell (0, 0) for instantaneous zero-stutter raising
        self.card.grid_rowconfigure(0, weight=1)
        self.card.grid_columnconfigure(0, weight=1)

        self.signin_frame = ctk.CTkFrame(self.card, fg_color="transparent")
        self.signup_frame = ctk.CTkFrame(self.card, fg_color="transparent")

        self.signin_frame.grid(row=0, column=0, sticky="nsew")
        self.signup_frame.grid(row=0, column=0, sticky="nsew")

        # Pre-build both views
        self._build_signin_view()
        self._build_signup_view()

        # Display Sign In view by default
        self.show_signin()

    # ==========================================================================
    # INSTANTANEOUS FRAME SWITCHING (Zero Stutter / Zero Flicker)
    # ==========================================================================
    def show_signin(self) -> None:
        """Instantly raises the Sign In frame to top with zero layout recalculation."""
        self.signin_frame.tkraise()
        if hasattr(self, "signin_seg"):
            self.signin_seg.set("Sign In")
        if hasattr(self, "signup_seg"):
            self.signup_seg.set("Sign In")
        self.login_msg_lbl.configure(text="")

    def show_signup(self) -> None:
        """Instantly raises the Create Account frame to top with zero layout recalculation."""
        self.signup_frame.tkraise()
        if hasattr(self, "signin_seg"):
            self.signin_seg.set("Create Account")
        if hasattr(self, "signup_seg"):
            self.signup_seg.set("Create Account")
        self.reg_msg_lbl.configure(text="")

    def _on_segment_click(self, choice: str) -> None:
        """Synchronizes segmented button toggles with frame raise."""
        if choice == "Create Account":
            self.show_signup()
        else:
            self.show_signin()

    def switch_mode(self, mode: str) -> None:
        """Compatibility wrapper for switching modes."""
        if mode == "Create Account":
            self.show_signup()
        else:
            self.show_signin()

    # ==========================================================================
    # 1. SIGN IN VIEW (Minimalist, Compact)
    # ==========================================================================
    def _build_signin_view(self) -> None:
        pad = ctk.CTkFrame(self.signin_frame, fg_color="transparent")
        pad.pack(fill="both", expand=True, padx=28, pady=22)

        # Top Rounded Icon Badge (44x44)
        badge = ctk.CTkFrame(
            pad,
            width=44,
            height=44,
            corner_radius=10,
            fg_color="#162032",
            border_width=1,
            border_color="#1e293b",
        )
        badge.pack(anchor="center", pady=(4, 8))
        badge.pack_propagate(False)

        ctk.CTkLabel(
            badge,
            text="✦",
            font=("Segoe UI", 18, "bold"),
            text_color="#38bdf8",
        ).place(relx=0.5, rely=0.5, anchor="center")

        # Heading & Subtitle
        ctk.CTkLabel(
            pad,
            text="Welcome back",
            font=("Segoe UI", 20, "bold"),
            text_color="#f9fafb",
        ).pack(anchor="center")

        ctk.CTkLabel(
            pad,
            text="Sign in to access Local Hire",
            font=("Segoe UI", 12),
            text_color="#94a3b8",
        ).pack(anchor="center", pady=(2, 10))

        # Compact Segmented Button Toggle
        self.signin_seg = ctk.CTkSegmentedButton(
            pad,
            values=["Sign In", "Create Account"],
            command=self._on_segment_click,
            font=("Segoe UI", 12, "bold"),
            selected_color="#2563eb",
            selected_hover_color="#1d4ed8",
            unselected_color="#0b0f19",
            unselected_hover_color="#1e293b",
            corner_radius=8,
            height=34,
        )
        self.signin_seg.pack(fill="x", pady=(0, 12))

        # Phone Field
        ctk.CTkLabel(
            pad,
            text="Phone Number",
            font=FONT_SMALL_BOLD,
            text_color="#cbd5e1",
        ).pack(anchor="w", pady=(0, 2))

        self.login_phone_entry = ctk.CTkEntry(
            pad,
            placeholder_text="e.g. 9876543210",
            height=38,
            font=FONT_BODY,
            fg_color="#0b0f19",
            border_color="#1e293b",
            border_width=1,
            corner_radius=8,
            text_color="#f8fafc",
            placeholder_text_color="#64748b",
        )
        self.login_phone_entry.pack(fill="x", pady=(0, 10))
        self.login_phone_entry.bind("<Return>", lambda _: self._handle_login())

        # Password Field
        ctk.CTkLabel(
            pad,
            text="Password",
            font=FONT_SMALL_BOLD,
            text_color="#cbd5e1",
        ).pack(anchor="w", pady=(0, 2))

        self.login_pass_entry = ctk.CTkEntry(
            pad,
            placeholder_text="••••••••",
            show="*",
            height=38,
            font=FONT_BODY,
            fg_color="#0b0f19",
            border_color="#1e293b",
            border_width=1,
            corner_radius=8,
            text_color="#f8fafc",
            placeholder_text_color="#64748b",
        )
        self.login_pass_entry.pack(fill="x", pady=(0, 2))
        self.login_pass_entry.bind("<Return>", lambda _: self._handle_login())

        # Status / Error Label
        self.login_msg_lbl = ctk.CTkLabel(
            pad,
            text="",
            font=FONT_SMALL_BOLD,
            text_color=COLOR_DANGER,
        )
        self.login_msg_lbl.pack(pady=(2, 4))

        # Full-Width Royal Blue Sign In Button
        self.btn_signin = ctk.CTkButton(
            pad,
            text="Sign In",
            font=("Segoe UI", 13, "bold"),
            height=40,
            fg_color="#2563eb",
            hover_color="#1d4ed8",
            corner_radius=8,
            command=self._handle_login,
        )
        self.btn_signin.pack(fill="x", pady=(2, 10))

        # Divider & Quick Demo Accounts
        rule = ctk.CTkFrame(pad, height=1, fg_color="#1e293b")
        rule.pack(fill="x", pady=(0, 8))

        demo_row = ctk.CTkFrame(pad, fg_color="transparent")
        demo_row.pack(fill="x", pady=(0, 8))

        ctk.CTkButton(
            demo_row,
            text="Admin",
            font=("Segoe UI", 11, "bold"),
            height=28,
            fg_color="#162032",
            hover_color="#1e293b",
            text_color="#c084fc",
            border_width=1,
            border_color="#1e293b",
            corner_radius=8,
            command=lambda: self._prefill_login("0000000000", "admin123"),
        ).pack(side="left", expand=True, fill="x", padx=(0, 3))

        ctk.CTkButton(
            demo_row,
            text="Employer",
            font=("Segoe UI", 11, "bold"),
            height=28,
            fg_color="#162032",
            hover_color="#1e293b",
            text_color="#60a5fa",
            border_width=1,
            border_color="#1e293b",
            corner_radius=8,
            command=lambda: self._prefill_login("9876543210", "pass123"),
        ).pack(side="left", expand=True, fill="x", padx=3)

        ctk.CTkButton(
            demo_row,
            text="Worker",
            font=("Segoe UI", 11, "bold"),
            height=28,
            fg_color="#162032",
            hover_color="#1e293b",
            text_color="#4ade80",
            border_width=1,
            border_color="#1e293b",
            corner_radius=8,
            command=lambda: self._prefill_login("9123456789", "pass123"),
        ).pack(side="left", expand=True, fill="x", padx=(3, 0))

        # Clean Footer Clickable Link
        ctk.CTkButton(
            pad,
            text="Don't have an account? Create Account",
            font=("Segoe UI", 11),
            text_color="#60a5fa",
            hover_color="#162032",
            fg_color="transparent",
            height=24,
            cursor="hand2",
            command=self.show_signup,
        ).pack(anchor="center")

    # ==========================================================================
    # 2. CREATE ACCOUNT VIEW (Ultra Compact 2-Column Inputs Fitting 540px)
    # ==========================================================================
    def _build_signup_view(self) -> None:
        pad = ctk.CTkFrame(self.signup_frame, fg_color="transparent")
        pad.pack(fill="both", expand=True, padx=28, pady=16)

        # Top Badge (40x40)
        badge = ctk.CTkFrame(
            pad,
            width=38,
            height=38,
            corner_radius=10,
            fg_color="#162032",
            border_width=1,
            border_color="#1e293b",
        )
        badge.pack(anchor="center", pady=(0, 4))
        badge.pack_propagate(False)

        ctk.CTkLabel(
            badge,
            text="✦",
            font=("Segoe UI", 16, "bold"),
            text_color="#38bdf8",
        ).place(relx=0.5, rely=0.5, anchor="center")

        # Heading & Subtitle
        ctk.CTkLabel(
            pad,
            text="Create an account",
            font=("Segoe UI", 18, "bold"),
            text_color="#f9fafb",
        ).pack(anchor="center")

        ctk.CTkLabel(
            pad,
            text="Sign up for direct Kerala micro-employment",
            font=("Segoe UI", 11),
            text_color="#94a3b8",
        ).pack(anchor="center", pady=(1, 8))

        # Compact Segmented Button Toggle
        self.signup_seg = ctk.CTkSegmentedButton(
            pad,
            values=["Sign In", "Create Account"],
            command=self._on_segment_click,
            font=("Segoe UI", 12, "bold"),
            selected_color="#2563eb",
            selected_hover_color="#1d4ed8",
            unselected_color="#0b0f19",
            unselected_hover_color="#1e293b",
            corner_radius=8,
            height=32,
        )
        self.signup_seg.pack(fill="x", pady=(0, 8))

        # Full Name
        ctk.CTkLabel(
            pad,
            text="Full Name / Business Name",
            font=FONT_SMALL_BOLD,
            text_color="#cbd5e1",
        ).pack(anchor="w", pady=(0, 1))

        self.reg_name_entry = ctk.CTkEntry(
            pad,
            placeholder_text="e.g. Rahul Sharma or Metro Cafe",
            height=32,
            font=FONT_BODY,
            fg_color="#0b0f19",
            border_color="#1e293b",
            border_width=1,
            corner_radius=8,
            text_color="#f8fafc",
            placeholder_text_color="#64748b",
        )
        self.reg_name_entry.pack(fill="x", pady=(0, 6))

        # Phone Number
        ctk.CTkLabel(
            pad,
            text="Phone Number (10 digits)",
            font=FONT_SMALL_BOLD,
            text_color="#cbd5e1",
        ).pack(anchor="w", pady=(0, 1))

        self.reg_phone_entry = ctk.CTkEntry(
            pad,
            placeholder_text="e.g. 9845012345",
            height=32,
            font=FONT_BODY,
            fg_color="#0b0f19",
            border_color="#1e293b",
            border_width=1,
            corner_radius=8,
            text_color="#f8fafc",
            placeholder_text_color="#64748b",
        )
        self.reg_phone_entry.pack(fill="x", pady=(0, 6))

        # Account Type Selector
        ctk.CTkLabel(
            pad,
            text="Account Type",
            font=FONT_SMALL_BOLD,
            text_color="#cbd5e1",
        ).pack(anchor="w", pady=(0, 1))

        self.reg_role_var = ctk.StringVar(value="worker")
        self.reg_role_seg = ctk.CTkSegmentedButton(
            pad,
            values=["worker", "employer"],
            variable=self.reg_role_var,
            font=FONT_SMALL_BOLD,
            selected_color="#2563eb",
            selected_hover_color="#1d4ed8",
            unselected_color="#0b0f19",
            unselected_hover_color="#1e293b",
            corner_radius=8,
            height=30,
        )
        self.reg_role_seg.pack(fill="x", pady=(0, 6))

        # District and Locality 2-Column Row
        geo_box = ctk.CTkFrame(pad, fg_color="transparent")
        geo_box.pack(fill="x", pady=(0, 6))

        dist_col = ctk.CTkFrame(geo_box, fg_color="transparent")
        dist_col.pack(side="left", fill="x", expand=True, padx=(0, 4))
        ctk.CTkLabel(
            dist_col,
            text="District",
            font=FONT_SMALL_BOLD,
            text_color="#cbd5e1",
        ).pack(anchor="w", pady=(0, 1))

        self.reg_district_menu = ctk.CTkOptionMenu(
            dist_col,
            values=DISTRICTS,
            command=self._on_district_changed,
            font=FONT_SMALL,
            fg_color="#0b0f19",
            button_color="#162032",
            button_hover_color="#1e293b",
            corner_radius=8,
            height=32,
        )
        self.reg_district_menu.pack(fill="x")
        self.reg_district_menu.set(DISTRICTS[0])

        loc_col = ctk.CTkFrame(geo_box, fg_color="transparent")
        loc_col.pack(side="left", fill="x", expand=True, padx=(4, 0))
        ctk.CTkLabel(
            loc_col,
            text="Locality",
            font=FONT_SMALL_BOLD,
            text_color="#cbd5e1",
        ).pack(anchor="w", pady=(0, 1))

        initial_localities = LOCALITIES_BY_DISTRICT[DISTRICTS[0]]
        self.reg_locality_menu = ctk.CTkOptionMenu(
            loc_col,
            values=initial_localities,
            font=FONT_SMALL,
            fg_color="#0b0f19",
            button_color="#162032",
            button_hover_color="#1e293b",
            corner_radius=8,
            height=32,
        )
        self.reg_locality_menu.pack(fill="x")
        self.reg_locality_menu.set(initial_localities[0])

        # Password and Confirm Password 2-Column Row
        pwd_box = ctk.CTkFrame(pad, fg_color="transparent")
        pwd_box.pack(fill="x", pady=(0, 2))

        pass1_col = ctk.CTkFrame(pwd_box, fg_color="transparent")
        pass1_col.pack(side="left", fill="x", expand=True, padx=(0, 4))
        ctk.CTkLabel(
            pass1_col,
            text="Password (min 6)",
            font=FONT_SMALL_BOLD,
            text_color="#cbd5e1",
        ).pack(anchor="w", pady=(0, 1))

        self.reg_pass_entry = ctk.CTkEntry(
            pass1_col,
            placeholder_text="••••••••",
            show="*",
            height=32,
            font=FONT_BODY,
            fg_color="#0b0f19",
            border_color="#1e293b",
            border_width=1,
            corner_radius=8,
            text_color="#f8fafc",
            placeholder_text_color="#64748b",
        )
        self.reg_pass_entry.pack(fill="x")

        pass2_col = ctk.CTkFrame(pwd_box, fg_color="transparent")
        pass2_col.pack(side="left", fill="x", expand=True, padx=(4, 0))
        ctk.CTkLabel(
            pass2_col,
            text="Confirm Password",
            font=FONT_SMALL_BOLD,
            text_color="#cbd5e1",
        ).pack(anchor="w", pady=(0, 1))

        self.reg_pass_confirm_entry = ctk.CTkEntry(
            pass2_col,
            placeholder_text="••••••••",
            show="*",
            height=32,
            font=FONT_BODY,
            fg_color="#0b0f19",
            border_color="#1e293b",
            border_width=1,
            corner_radius=8,
            text_color="#f8fafc",
            placeholder_text_color="#64748b",
        )
        self.reg_pass_confirm_entry.pack(fill="x")
        self.reg_pass_confirm_entry.bind("<Return>", lambda _: self._handle_register())

        # Status / Error Label
        self.reg_msg_lbl = ctk.CTkLabel(
            pad,
            text="",
            font=FONT_SMALL_BOLD,
            text_color=COLOR_DANGER,
        )
        self.reg_msg_lbl.pack(pady=(1, 2))

        # Primary Register Button
        self.btn_register = ctk.CTkButton(
            pad,
            text="Create Account",
            font=("Segoe UI", 13, "bold"),
            height=38,
            fg_color="#2563eb",
            hover_color="#1d4ed8",
            corner_radius=8,
            command=self._handle_register,
        )
        self.btn_register.pack(fill="x", pady=(1, 6))

        # Footer Link to Sign In
        ctk.CTkButton(
            pad,
            text="Already have an account? Sign In",
            font=("Segoe UI", 11),
            text_color="#60a5fa",
            hover_color="#162032",
            fg_color="transparent",
            height=24,
            cursor="hand2",
            command=self.show_signin,
        ).pack(anchor="center")

    # ==========================================================================
    # AUTHENTICATION LOGIC & HANDLERS (Completely Intact)
    # ==========================================================================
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

        coords = get_coordinates_for_locality(locality)
        lat_val, lon_val = coords if coords else (None, None)

        ok, msg = self.app.session.register(
            name=name,
            phone=phone,
            password=pwd,
            role=role,
            district=district,
            locality=locality,
            latitude=lat_val,
            longitude=lon_val,
            location_accuracy="approximate",
        )

        if ok:
            self.reg_msg_lbl.configure(text=msg, text_color=COLOR_SUCCESS)
            # Switch instantaneously to Sign In view and pre-fill registered phone
            self.show_signin()
            self.login_phone_entry.delete(0, "end")
            self.login_phone_entry.insert(0, phone)
            self.login_pass_entry.delete(0, "end")
            self.login_msg_lbl.configure(text="Account created! Enter password to sign in.", text_color=COLOR_SUCCESS)
        else:
            self.reg_msg_lbl.configure(text=msg, text_color=COLOR_DANGER)


if __name__ == "__main__":
    from main import main
    main()
