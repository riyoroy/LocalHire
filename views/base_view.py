"""
Base View and UI Styling Architecture for Local Hire.
Provides unified modern tokens, typography, header ribbon, and modal dialogs.
"""

import os
import sys

# Ensure project root directory is on sys.path so direct file execution works
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from typing import Any, Callable, Dict, Optional, Tuple
import customtkinter as ctk

# ==============================================================================
# MODERN OBSIDIAN & INDIGO DESIGN SYSTEM TOKENS
# ==============================================================================

# Vibrant Brand Accents
COLOR_PRIMARY = "#6366f1"         # Electric Indigo
COLOR_PRIMARY_HOVER = "#4f46e5"   # Deep Indigo
COLOR_SECONDARY = "#334155"       # Slate
COLOR_SECONDARY_HOVER = "#1e293b" # Darker Slate

# Outlined Secondary Action Buttons
COLOR_BTN_SECONDARY_BG = "#1e293b"
COLOR_BTN_SECONDARY_HOVER = "#334155"
COLOR_BTN_SECONDARY_BORDER = "#334155"

# Feedback & Status Accents
COLOR_SUCCESS = "#10b981"         # Emerald
COLOR_SUCCESS_HOVER = "#059669"
COLOR_WARNING = "#f59e0b"         # Amber
COLOR_WARNING_HOVER = "#d97706"
COLOR_DANGER = "#ef4444"          # Rose / Red
COLOR_DANGER_HOVER = "#dc2626"

# Structural Theme Colors (Light Mode, Dark Mode)
COLOR_BG = ("#f8fafc", "#0b0f19")             # Deep obsidian canvas
COLOR_CARD = ("#ffffff", "#111827")           # Slate-900 surface
COLOR_CARD_HOVER = ("#f1f5f9", "#1f2937")     # Slate-800 interactive hover
COLOR_CARD_ALT = ("#f1f5f9", "#162032")       # Elevated card background (#162032)
COLOR_BORDER = ("#e2e8f0", "#1e293b")         # Hairline borders
COLOR_BORDER_LIGHT = ("#cbd5e1", "#334155")   # Prominent borders
COLOR_INPUT_BG = ("#ffffff", "#172339")       # Form input fields

# Uniform CTkTabview Obsidian Styling
TABVIEW_STYLE = {
    "fg_color": "#111827",
    "border_width": 1,
    "border_color": "#1e293b",
    "corner_radius": 14,
    "segmented_button_fg_color": "#0f172a",
    "segmented_button_selected_color": "#6366f1",
    "segmented_button_selected_hover_color": "#4f46e5",
    "segmented_button_unselected_color": "#111827",
    "segmented_button_unselected_hover_color": "#1e293b",
}

# Text Palette
COLOR_TITLE_TEXT = ("#0f172a", "#f9fafb")     # Crisp white in dark mode
COLOR_BODY_TEXT = ("#334155", "#e2e8f0")      # High contrast readability
COLOR_MUTED_TEXT = ("#64748b", "#94a3b8")     # Cool slate secondary text
COLOR_DIM_TEXT = ("#94a3b8", "#64748b")       # Subtle micro labels

# Typography Hierarchy
FONT_FAMILY = "Segoe UI"
FONT_HERO = (FONT_FAMILY, 24, "bold")
FONT_TITLE = (FONT_FAMILY, 19, "bold")
FONT_SECTION = (FONT_FAMILY, 16, "bold")
FONT_CARD_TITLE = (FONT_FAMILY, 14, "bold")
FONT_BODY = (FONT_FAMILY, 13)
FONT_BODY_BOLD = (FONT_FAMILY, 13, "bold")
FONT_SMALL = (FONT_FAMILY, 11)
FONT_SMALL_BOLD = (FONT_FAMILY, 11, "bold")
FONT_BADGE = (FONT_FAMILY, 10, "bold")


class BaseView(ctk.CTkFrame):
    """Base class for all views providing header ribbons, dialogs, and component helpers."""

    def __init__(self, master: Any, app: Any, **kwargs: Any) -> None:
        super().__init__(master, fg_color="transparent", **kwargs)
        self.app = app

    def create_header(self, title: str, subtitle: Optional[str] = None) -> ctk.CTkFrame:
        """Constructs a responsive modern header banner with branding, profile badge, and actions."""
        header = ctk.CTkFrame(
            self,
            fg_color=COLOR_CARD,
            corner_radius=14,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        header.pack(fill="x", padx=20, pady=(14, 10))

        # Left: App Brand & View Title
        left_box = ctk.CTkFrame(header, fg_color="transparent")
        left_box.pack(side="left", padx=18, pady=12)

        # Brand Badge + Breadcrumb title
        top_line = ctk.CTkFrame(left_box, fg_color="transparent")
        top_line.pack(anchor="w")

        brand_badge = ctk.CTkLabel(
            top_line,
            text=" LOCAL HIRE ",
            font=FONT_BADGE,
            fg_color=COLOR_PRIMARY,
            text_color="#ffffff",
            corner_radius=6,
        )
        brand_badge.pack(side="left", padx=(0, 10))

        app_title = ctk.CTkLabel(
            top_line,
            text=title,
            font=FONT_TITLE,
            text_color=COLOR_TITLE_TEXT,
        )
        app_title.pack(side="left")

        if subtitle:
            sub_lbl = ctk.CTkLabel(
                left_box,
                text=subtitle,
                font=FONT_SMALL,
                text_color=COLOR_MUTED_TEXT,
            )
            sub_lbl.pack(anchor="w", pady=(3, 0))

        # Right: User info, Rating, Role & Logout
        right_box = ctk.CTkFrame(header, fg_color="transparent")
        right_box.pack(side="right", padx=18, pady=12)

        user = self.app.session.current_user
        if user:
            # User Identity Frame
            identity_frame = ctk.CTkFrame(
                right_box,
                fg_color=COLOR_CARD_ALT,
                corner_radius=10,
                border_width=1,
                border_color=COLOR_BORDER,
            )
            identity_frame.pack(side="left", padx=(0, 12))

            id_inner = ctk.CTkFrame(identity_frame, fg_color="transparent")
            id_inner.pack(fill="both", expand=True, padx=12, pady=6)

            # Name and Locality
            name_box = ctk.CTkFrame(id_inner, fg_color="transparent")
            name_box.pack(side="left", padx=(0, 12))

            ctk.CTkLabel(
                name_box,
                text=user["name"],
                font=FONT_BODY_BOLD,
                text_color=COLOR_TITLE_TEXT,
            ).pack(anchor="w")

            ctk.CTkLabel(
                name_box,
                text=f"📍 {user.get('locality', 'Kerala')}",
                font=FONT_SMALL,
                text_color=COLOR_MUTED_TEXT,
            ).pack(anchor="w")

            # Role Chip
            role_text = user["role"].upper()
            role_colors = {
                "admin": ("#7c3aed", "#ede9fe"),
                "employer": ("#0284c7", "#e0f2fe"),
                "worker": ("#059669", "#d1fae5"),
            }
            bg_c, fg_c = role_colors.get(user["role"], (COLOR_PRIMARY, "#ffffff"))

            role_badge = ctk.CTkLabel(
                id_inner,
                text=f" {role_text} ",
                font=FONT_BADGE,
                fg_color=bg_c,
                text_color=fg_c,
                corner_radius=6,
            )
            role_badge.pack(side="left", padx=(0, 6))

            # Worker Rating Badge
            if user.get("role") == "worker":
                try:
                    import database
                    rating_data = database.get_worker_rating(user["user_id"])
                    if rating_data.review_count > 0 and rating_data.avg_rating is not None:
                        rate_text = f"★ {rating_data.avg_rating:.1f} ({rating_data.review_count})"
                        rate_bg = "#854d0e"
                        rate_fg = "#fef08a"
                    else:
                        rate_text = "★ New Worker"
                        rate_bg = "#1e293b"
                        rate_fg = "#93c5fd"

                    ctk.CTkLabel(
                        id_inner,
                        text=f" {rate_text} ",
                        font=FONT_BADGE,
                        fg_color=rate_bg,
                        text_color=rate_fg,
                        corner_radius=6,
                    ).pack(side="left", padx=(0, 4))
                except Exception:
                    pass

            # Warning Badges if blacklisted or suspended
            if user.get("is_blacklisted", 0) == 1:
                ctk.CTkLabel(
                    right_box,
                    text=" ⚠️ BLACKLISTED ",
                    font=FONT_BADGE,
                    fg_color=COLOR_DANGER,
                    text_color="#ffffff",
                    corner_radius=6,
                ).pack(side="left", padx=(0, 8))

            if user.get("is_suspended", 0) == 1:
                ctk.CTkLabel(
                    right_box,
                    text=" ⚠️ SUSPENDED ",
                    font=FONT_BADGE,
                    fg_color=COLOR_DANGER,
                    text_color="#ffffff",
                    corner_radius=6,
                ).pack(side="left", padx=(0, 8))

            # Clean Logout button
            logout_btn = ctk.CTkButton(
                right_box,
                text="Sign Out",
                width=80,
                height=34,
                font=FONT_SMALL_BOLD,
                fg_color=COLOR_BTN_SECONDARY_BG,
                hover_color=COLOR_DANGER,
                border_width=1,
                border_color=COLOR_BTN_SECONDARY_BORDER,
                corner_radius=8,
                command=self.app.logout,
            )
            logout_btn.pack(side="left")

        return header

    def show_modal(
        self,
        title: str,
        width: int = 520,
        height: int = 420,
    ) -> ctk.CTkToplevel:
        """Creates a centered modal dialog with polished borders and focus grab."""
        modal = ctk.CTkToplevel(self)
        modal.title(title)
        modal.geometry(f"{width}x{height}")
        modal.configure(fg_color=COLOR_BG)
        modal.transient(self.winfo_toplevel())
        modal.grab_set()

        # Center on screen / parent
        parent_x = self.winfo_toplevel().winfo_x()
        parent_y = self.winfo_toplevel().winfo_y()
        parent_w = self.winfo_toplevel().winfo_width()
        parent_h = self.winfo_toplevel().winfo_height()

        x = parent_x + max(0, (parent_w - width) // 2)
        y = parent_y + max(0, (parent_h - height) // 2)
        modal.geometry(f"{width}x{height}+{x}+{y}")

        # Escape key closes modal
        modal.bind("<Escape>", lambda e: modal.destroy())

        return modal

    def show_alert(self, title: str, message: str, is_error: bool = False) -> None:
        """Displays a clean informational or error popup dialog."""
        modal = self.show_modal(title, width=440, height=240)
        modal.resizable(False, False)

        card = ctk.CTkFrame(
            modal,
            fg_color=COLOR_CARD,
            corner_radius=14,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        card.pack(fill="both", expand=True, padx=18, pady=18)

        accent_bar = ctk.CTkFrame(
            card,
            height=4,
            fg_color=COLOR_DANGER if is_error else COLOR_PRIMARY,
            corner_radius=2,
        )
        accent_bar.pack(fill="x", padx=16, pady=(12, 8))

        title_color = COLOR_DANGER if is_error else COLOR_TITLE_TEXT
        title_label = ctk.CTkLabel(card, text=title, font=FONT_SECTION, text_color=title_color)
        title_label.pack(pady=(4, 6), padx=16)

        msg_label = ctk.CTkLabel(
            card,
            text=message,
            font=FONT_BODY,
            text_color=COLOR_BODY_TEXT,
            wraplength=380,
            justify="center",
        )
        msg_label.pack(pady=(4, 16), padx=16, fill="both", expand=True)

        btn = ctk.CTkButton(
            card,
            text="Close",
            font=FONT_BODY_BOLD,
            width=110,
            height=36,
            fg_color=COLOR_PRIMARY,
            hover_color=COLOR_PRIMARY_HOVER,
            corner_radius=8,
            command=modal.destroy,
        )
        btn.pack(pady=(0, 16))

    def create_empty_state(
        self,
        parent: Any,
        title: str,
        subtitle: str,
        icon: Optional[str] = None,
    ) -> ctk.CTkFrame:
        """Renders a styled empty-state card with bold heading and muted subtitle."""
        card = ctk.CTkFrame(
            parent,
            fg_color=COLOR_CARD_ALT,
            corner_radius=12,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        card.pack(fill="x", padx=16, pady=24)

        box = ctk.CTkFrame(card, fg_color="transparent")
        box.pack(padx=24, pady=28)

        if icon:
            ctk.CTkLabel(
                box,
                text=icon,
                font=(FONT_FAMILY, 26),
            ).pack(pady=(0, 6))

        ctk.CTkLabel(
            box,
            text=title,
            font=FONT_CARD_TITLE,
            text_color=COLOR_TITLE_TEXT,
        ).pack(pady=(0, 4))

        ctk.CTkLabel(
            box,
            text=subtitle,
            font=FONT_SMALL,
            text_color=COLOR_MUTED_TEXT,
            wraplength=460,
            justify="center",
        ).pack()

        return card


if __name__ == "__main__":
    from main import main
    main()
