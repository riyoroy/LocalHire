"""
Authentication View for Local Hire.
Features a clean, centered, single-column minimalist authentication card,
Kerala locality selectors, and one-click low-profile demo credentials.
"""

import os
import sys
from typing import Any, Optional
import customtkinter as ctk

# Ensure project root directory is on sys.path so direct file execution works
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from coordinates import DISTRICTS, LOCALITIES_BY_DISTRICT
from views.base_view import (
    BaseView,
    COLOR_SUCCESS,
    COLOR_DANGER,
    COLOR_TITLE_TEXT,
    COLOR_BODY_TEXT,
    COLOR_MUTED_TEXT,
    FONT_SECTION,
    FONT_CARD_TITLE,
    FONT_BODY,
    FONT_BODY_BOLD,
    FONT_SMALL,
    FONT_SMALL_BOLD,
    FONT_BADGE,
)


class _TabviewCompat:
    """Compatibility adapter for tests or legacy callers expecting self.tabview.set(...)."""

    def __init__(self, auth_view: "AuthView") -> None:
        self.auth_view = auth_view

    def set(self, tab_name: str) -> None:
        if "Register" in tab_name or "Create" in tab_name:
            self.auth_view.switch_mode("Create Account")
        else:
            self.auth_view.switch_mode("Sign In")


class AuthView(BaseView):
    """Clean, centered, single-column minimalist authentication interface."""

    def __init__(self, master: Any, app: Any, **kwargs: Any) -> None:
        super().__init__(master, app, **kwargs)
        self.pack(fill="both", expand=True)

        # Legacy compatibility helper
        self.tabview = _TabviewCompat(self)

        self._build_ui()

    def _build_ui(self) -> None:
        """Constructs a centered, minimalist authentication card."""
        # Outer container filling the canvas with deep obsidian background
        self.wrapper = ctk.CTkFrame(self, fg_color="#0b0f19")
        self.wrapper.pack(fill="both", expand=True)

        # Centered Sleek Auth Card (width=420, corner_radius=16, fg_color="#111827", border_color="#1e293b")
        self.card = ctk.CTkFrame(
            self.wrapper,
            width=420,
            corner_radius=16,
            fg_color="#111827",
            border_width=1,
            border_color="#1e293b",
        )
        self.card.place(relx=0.5, rely=0.5, anchor="center")

        # Inner padding frame
        self.inner = ctk.CTkFrame(self.card, fg_color="transparent")
        self.inner.pack(padx=28, pady=26, fill="both", expand=True)

        # Rounded Icon Badge (44x44, corner_radius=10, fg_color="#162032", border_color="#1e293b")
        icon_badge = ctk.CTkFrame(
            self.inner,
            width=44,
            height=44,
            corner_radius=10,
            fg_color="#162032",
            border_width=1,
            border_color="#1e293b",
        )
        icon_badge.pack(anchor="center", pady=(0, 10))
        icon_badge.pack_propagate(False)

        badge_lbl = ctk.CTkLabel(
            icon_badge,
            text="✦",
            font=("Segoe UI", 18, "bold"),
            text_color="#38bdf8",
        )
        badge_lbl.place(relx=0.5, rely=0.5, anchor="center")

        # Bold Centered Heading
        self.heading_lbl = ctk.CTkLabel(
            self.inner,
            text="Welcome back",
            font=("Segoe UI", 20, "bold"),
            text_color="#f9fafb",
        )
        self.heading_lbl.pack(anchor="center")

        # Muted Subtitle
        self.subtitle_lbl = ctk.CTkLabel(
            self.inner,
            text="Sign in to access Local Hire",
            font=("Segoe UI", 12),
            text_color="#94a3b8",
        )
        self.subtitle_lbl.pack(anchor="center", pady=(3, 14))

        # Compact Centered Segmented Toggle between Sign In and Create Account
        self.mode_var = ctk.StringVar(value="Sign In")
        self.mode_seg = ctk.CTkSegmentedButton(
            self.inner,
            values=["Sign In", "Create Account"],
            variable=self.mode_var,
            command=self._on_mode_change,
            font=("Segoe UI", 12, "bold"),
            selected_color="#2563eb",
            selected_hover_color="#1d4ed8",
            unselected_color="#0b0f19",
            unselected_hover_color="#1e293b",
            corner_radius=8,
            height=36,
        )
        self.mode_seg.pack(fill="x", pady=(0, 12))

        # Sub-frames for Login and Register
        self.login_frame = ctk.CTkFrame(self.inner, fg_color="transparent")
        self.register_frame = ctk.CTkFrame(self.inner, fg_color="transparent")

        self._build_login_form()
        self._build_register_form()

        # Initial display
        self.switch_mode("Sign In")

    def _on_mode_change(self, mode: str) -> None:
        self.switch_mode(mode)

    def switch_mode(self, mode: str) -> None:
        """Toggles cleanly between Sign In and Create Account views."""
        self.mode_var.set(mode)
        if mode == "Sign In":
            self.register_frame.pack_forget()
            self.login_frame.pack(fill="x")
            self.heading_lbl.configure(text="Welcome back")
            self.subtitle_lbl.configure(text="Sign in to access Local Hire")
            self.login_msg_lbl.configure(text="")
        else:
            self.login_frame.pack_forget()
            self.register_frame.pack(fill="x")
            self.heading_lbl.configure(text="Create an account")
            self.subtitle_lbl.configure(text="Sign up for direct Kerala micro-employment")
            self.reg_msg_lbl.configure(text="")

    # ==========================================================================
    # LOGIN FORM
    # ==========================================================================
    def _build_login_form(self) -> None:
        container = self.login_frame

        # Phone Number
        ctk.CTkLabel(
            container,
            text="Phone Number",
            font=FONT_SMALL_BOLD,
            text_color="#cbd5e1",
        ).pack(anchor="w", pady=(2, 3))

        self.login_phone_entry = ctk.CTkEntry(
            container,
            placeholder_text="e.g. 9876543210",
            height=40,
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

        # Password
        ctk.CTkLabel(
            container,
            text="Password",
            font=FONT_SMALL_BOLD,
            text_color="#cbd5e1",
        ).pack(anchor="w", pady=(0, 3))

        self.login_pass_entry = ctk.CTkEntry(
            container,
            placeholder_text="••••••••",
            show="*",
            height=40,
            font=FONT_BODY,
            fg_color="#0b0f19",
            border_color="#1e293b",
            border_width=1,
            corner_radius=8,
            text_color="#f8fafc",
            placeholder_text_color="#64748b",
        )
        self.login_pass_entry.pack(fill="x", pady=(0, 4))
        self.login_pass_entry.bind("<Return>", lambda _: self._handle_login())

        # Status / Error Label
        self.login_msg_lbl = ctk.CTkLabel(
            container,
            text="",
            font=FONT_SMALL_BOLD,
            text_color=COLOR_DANGER,
        )
        self.login_msg_lbl.pack(pady=(2, 6))

        # Full-width Bright Royal Blue CTA Button
        self.btn_signin = ctk.CTkButton(
            container,
            text="Sign In",
            font=("Segoe UI", 13, "bold"),
            height=42,
            fg_color="#2563eb",
            hover_color="#1d4ed8",
            corner_radius=8,
            command=self._handle_login,
        )
        self.btn_signin.pack(fill="x", pady=(2, 14))

        # Divider rule
        rule = ctk.CTkFrame(container, height=1, fg_color="#1e293b")
        rule.pack(fill="x", pady=(0, 10))

        # Subtle Demo Account Bar & Footer
        demo_header = ctk.CTkLabel(
            container,
            text="QUICK FILL DEMO ACCOUNTS",
            font=("Segoe UI", 9, "bold"),
            text_color="#64748b",
        )
        demo_header.pack(anchor="w", pady=(0, 6))

        pills_box = ctk.CTkFrame(container, fg_color="transparent")
        pills_box.pack(fill="x", pady=(0, 2))

        admin_demo = ctk.CTkButton(
            pills_box,
            text="Admin",
            font=("Segoe UI", 11, "bold"),
            height=30,
            fg_color="#162032",
            hover_color="#1e293b",
            text_color="#c084fc",
            border_width=1,
            border_color="#1e293b",
            corner_radius=8,
            command=lambda: self._prefill_login("0000000000", "admin123"),
        )
        admin_demo.pack(side="left", expand=True, fill="x", padx=(0, 4))

        emp_demo = ctk.CTkButton(
            pills_box,
            text="Employer",
            font=("Segoe UI", 11, "bold"),
            height=30,
            fg_color="#162032",
            hover_color="#1e293b",
            text_color="#60a5fa",
            border_width=1,
            border_color="#1e293b",
            corner_radius=8,
            command=lambda: self._prefill_login("9876543210", "pass123"),
        )
        emp_demo.pack(side="left", expand=True, fill="x", padx=4)

        worker_demo = ctk.CTkButton(
            pills_box,
            text="Worker",
            font=("Segoe UI", 11, "bold"),
            height=30,
            fg_color="#162032",
            hover_color="#1e293b",
            text_color="#4ade80",
            border_width=1,
            border_color="#1e293b",
            corner_radius=8,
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
    # REGISTER FORM
    # ==========================================================================
    def _build_register_form(self) -> None:
        container = self.register_frame

        # Full Name
        ctk.CTkLabel(
            container,
            text="Full Name / Business Name",
            font=FONT_SMALL_BOLD,
            text_color="#cbd5e1",
        ).pack(anchor="w", pady=(0, 2))

        self.reg_name_entry = ctk.CTkEntry(
            container,
            placeholder_text="e.g. Rahul Sharma or Metro Cafe",
            height=36,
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
            container,
            text="Phone Number (10 digits)",
            font=FONT_SMALL_BOLD,
            text_color="#cbd5e1",
        ).pack(anchor="w", pady=(0, 2))

        self.reg_phone_entry = ctk.CTkEntry(
            container,
            placeholder_text="e.g. 9845012345",
            height=36,
            font=FONT_BODY,
            fg_color="#0b0f19",
            border_color="#1e293b",
            border_width=1,
            corner_radius=8,
            text_color="#f8fafc",
            placeholder_text_color="#64748b",
        )
        self.reg_phone_entry.pack(fill="x", pady=(0, 6))

        # Role Selector (Account Type)
        ctk.CTkLabel(
            container,
            text="Account Type",
            font=FONT_SMALL_BOLD,
            text_color="#cbd5e1",
        ).pack(anchor="w", pady=(0, 2))

        self.reg_role_var = ctk.StringVar(value="worker")
        self.reg_role_seg = ctk.CTkSegmentedButton(
            container,
            values=["worker", "employer"],
            variable=self.reg_role_var,
            font=FONT_SMALL_BOLD,
            selected_color="#2563eb",
            selected_hover_color="#1d4ed8",
            unselected_color="#0b0f19",
            unselected_hover_color="#1e293b",
            corner_radius=8,
            height=34,
        )
        self.reg_role_seg.pack(fill="x", pady=(0, 6))

        # District and Locality Row
        geo_box = ctk.CTkFrame(container, fg_color="transparent")
        geo_box.pack(fill="x", pady=(0, 6))

        # District
        dist_frame = ctk.CTkFrame(geo_box, fg_color="transparent")
        dist_frame.pack(side="left", fill="x", expand=True, padx=(0, 5))
        ctk.CTkLabel(
            dist_frame,
            text="District",
            font=FONT_SMALL_BOLD,
            text_color="#cbd5e1",
        ).pack(anchor="w", pady=(0, 2))

        self.reg_district_menu = ctk.CTkOptionMenu(
            dist_frame,
            values=DISTRICTS,
            command=self._on_district_changed,
            font=FONT_SMALL,
            fg_color="#0b0f19",
            button_color="#162032",
            button_hover_color="#1e293b",
            corner_radius=8,
            height=34,
        )
        self.reg_district_menu.pack(fill="x")
        self.reg_district_menu.set(DISTRICTS[0])

        # Locality
        loc_frame = ctk.CTkFrame(geo_box, fg_color="transparent")
        loc_frame.pack(side="left", fill="x", expand=True, padx=(5, 0))
        ctk.CTkLabel(
            loc_frame,
            text="Locality",
            font=FONT_SMALL_BOLD,
            text_color="#cbd5e1",
        ).pack(anchor="w", pady=(0, 2))

        initial_localities = LOCALITIES_BY_DISTRICT[DISTRICTS[0]]
        self.reg_locality_menu = ctk.CTkOptionMenu(
            loc_frame,
            values=initial_localities,
            font=FONT_SMALL,
            fg_color="#0b0f19",
            button_color="#162032",
            button_hover_color="#1e293b",
            corner_radius=8,
            height=34,
        )
        self.reg_locality_menu.pack(fill="x")
        self.reg_locality_menu.set(initial_localities[0])

        # Password
        ctk.CTkLabel(
            container,
            text="Password (min 6 characters)",
            font=FONT_SMALL_BOLD,
            text_color="#cbd5e1",
        ).pack(anchor="w", pady=(0, 2))

        self.reg_pass_entry = ctk.CTkEntry(
            container,
            placeholder_text="••••••••",
            show="*",
            height=36,
            font=FONT_BODY,
            fg_color="#0b0f19",
            border_color="#1e293b",
            border_width=1,
            corner_radius=8,
            text_color="#f8fafc",
            placeholder_text_color="#64748b",
        )
        self.reg_pass_entry.pack(fill="x", pady=(0, 6))

        # Confirm Password
        ctk.CTkLabel(
            container,
            text="Confirm Password",
            font=FONT_SMALL_BOLD,
            text_color="#cbd5e1",
        ).pack(anchor="w", pady=(0, 2))

        self.reg_pass_confirm_entry = ctk.CTkEntry(
            container,
            placeholder_text="••••••••",
            show="*",
            height=36,
            font=FONT_BODY,
            fg_color="#0b0f19",
            border_color="#1e293b",
            border_width=1,
            corner_radius=8,
            text_color="#f8fafc",
            placeholder_text_color="#64748b",
        )
        self.reg_pass_confirm_entry.pack(fill="x", pady=(0, 4))
        self.reg_pass_confirm_entry.bind("<Return>", lambda _: self._handle_register())

        # Message Label
        self.reg_msg_lbl = ctk.CTkLabel(
            container,
            text="",
            font=FONT_SMALL_BOLD,
            text_color=COLOR_DANGER,
        )
        self.reg_msg_lbl.pack(pady=(2, 4))

        # Primary Register Button
        self.btn_register = ctk.CTkButton(
            container,
            text="Create Account",
            font=("Segoe UI", 13, "bold"),
            height=42,
            fg_color="#2563eb",
            hover_color="#1d4ed8",
            corner_radius=8,
            command=self._handle_register,
        )
        self.btn_register.pack(fill="x", pady=(2, 4))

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
            self.switch_mode("Sign In")
            self.login_phone_entry.delete(0, "end")
            self.login_phone_entry.insert(0, phone)
            self.login_pass_entry.delete(0, "end")
            self.login_msg_lbl.configure(text="Account created! Enter your password to sign in.", text_color=COLOR_SUCCESS)
        else:
            self.reg_msg_lbl.configure(text=msg, text_color=COLOR_DANGER)


if __name__ == "__main__":
    from main import main
    main()
