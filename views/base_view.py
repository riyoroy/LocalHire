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
from PIL import Image, ImageOps
from tkintermapview import TkinterMapView

from coordinates import (
    resolve_coordinates,
    calculate_distance_coords,
    format_distance,
    format_accuracy_label,
    validate_kerala_coordinates,
)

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

    def show_confirm_dialog(
        self,
        title: str,
        message: str,
        confirm_text: str = "Confirm",
        cancel_text: str = "Cancel",
        is_danger: bool = False,
        on_confirm: Optional[Callable[[], None]] = None,
    ) -> None:
        """Displays a confirmation modal dialog and invokes on_confirm only if confirmed."""
        modal = self.show_modal(title, width=460, height=250)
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
            fg_color=COLOR_DANGER if is_danger else COLOR_SUCCESS,
            corner_radius=2,
        )
        accent_bar.pack(fill="x", padx=16, pady=(12, 8))

        ctk.CTkLabel(
            card,
            text=title,
            font=FONT_SECTION,
            text_color=COLOR_TITLE_TEXT,
        ).pack(pady=(4, 6), padx=16)

        ctk.CTkLabel(
            card,
            text=message,
            font=FONT_BODY,
            text_color=COLOR_BODY_TEXT,
            wraplength=400,
            justify="center",
        ).pack(pady=(4, 14), padx=16, fill="both", expand=True)

        btn_row = ctk.CTkFrame(card, fg_color="transparent")
        btn_row.pack(fill="x", padx=18, pady=(0, 16))

        ctk.CTkButton(
            btn_row,
            text=cancel_text,
            font=FONT_BODY_BOLD,
            height=36,
            fg_color=COLOR_BTN_SECONDARY_BG,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            corner_radius=8,
            command=modal.destroy,
        ).pack(side="left", expand=True, fill="x", padx=(0, 6))

        def handle_confirm() -> None:
            modal.destroy()
            if on_confirm:
                on_confirm()

        ctk.CTkButton(
            btn_row,
            text=confirm_text,
            font=FONT_BODY_BOLD,
            height=36,
            fg_color=COLOR_DANGER if is_danger else COLOR_SUCCESS,
            hover_color=COLOR_DANGER_HOVER if is_danger else COLOR_SUCCESS_HOVER,
            corner_radius=8,
            command=handle_confirm,
        ).pack(side="right", expand=True, fill="x", padx=(6, 0))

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

    def show_map_preview_modal(
        self,
        worker_label: str,
        worker_lat: Optional[float],
        worker_lon: Optional[float],
        job_label: str,
        job_lat: Optional[float],
        job_lon: Optional[float],
        title: str = "Location Map Overview",
        show_worker_coords: bool = True,
    ) -> None:
        """Displays an interactive OpenStreetMap view with Worker (blue) and Job (red) markers."""
        w_coords = resolve_coordinates(worker_label, worker_lat, worker_lon)
        j_coords = resolve_coordinates(job_label, job_lat, job_lon)

        if not w_coords or not j_coords:
            self.show_alert(
                "Map Preview Unavailable",
                "Accurate coordinates are missing for one or both locations.",
                is_error=True,
            )
            return

        w_lat, w_lon = w_coords
        j_lat, j_lon = j_coords
        dist_km = calculate_distance_coords(w_lat, w_lon, j_lat, j_lon)
        dist_str = format_distance(dist_km)

        modal = self.show_modal(title=title, width=820, height=640)
        modal.minsize(680, 520)

        card = ctk.CTkFrame(
            modal,
            fg_color=COLOR_CARD,
            corner_radius=14,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        card.pack(fill="both", expand=True, padx=14, pady=14)

        # Header Summary
        info_box = ctk.CTkFrame(
            card,
            fg_color=COLOR_CARD_ALT,
            corner_radius=10,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        info_box.pack(fill="x", padx=14, pady=(12, 8))

        info_inner = ctk.CTkFrame(info_box, fg_color="transparent")
        info_inner.pack(fill="x", padx=12, pady=10)

        top_info = ctk.CTkFrame(info_inner, fg_color="transparent")
        top_info.pack(fill="x")

        worker_header_txt = (
            f"● Worker: {worker_label} ({w_lat:.4f}, {w_lon:.4f})"
            if show_worker_coords
            else f"● Worker Area: {worker_label}"
        )
        ctk.CTkLabel(
            top_info,
            text=worker_header_txt,
            font=FONT_SMALL_BOLD,
            text_color="#60a5fa",
        ).pack(side="left")

        ctk.CTkLabel(
            top_info,
            text=f" {dist_str} ",
            font=FONT_BADGE,
            fg_color="#064e3b",
            text_color="#34d399",
            corner_radius=6,
        ).pack(side="right")

        ctk.CTkLabel(
            info_inner,
            text=f"● Job Workplace: {job_label} ({j_lat:.4f}, {j_lon:.4f})",
            font=FONT_SMALL_BOLD,
            text_color="#f87171",
        ).pack(anchor="w", pady=(4, 0))

        # Bottom Controls Bar (packed before map so it stays pinned)
        btn_box = ctk.CTkFrame(card, fg_color="transparent")
        btn_box.pack(side="bottom", fill="x", padx=14, pady=(6, 12))

        ctk.CTkLabel(
            btn_box,
            text="Drag to pan • Scroll to zoom • © OpenStreetMap contributors",
            font=FONT_SMALL,
            text_color=COLOR_MUTED_TEXT,
        ).pack(side="left")

        ctk.CTkButton(
            btn_box,
            text="Close",
            font=FONT_BODY_BOLD,
            width=100,
            height=34,
            fg_color=COLOR_BTN_SECONDARY_BG,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            corner_radius=8,
            command=modal.destroy,
        ).pack(side="right")

        # Interactive OpenStreetMap Container
        map_container = ctk.CTkFrame(
            card,
            fg_color="#0f172a",
            corner_radius=10,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        map_container.pack(fill="both", expand=True, padx=14, pady=(0, 6))

        map_widget = TkinterMapView(
            map_container,
            width=760,
            height=430,
            corner_radius=10,
            user_agent="LocalHireDesktopApp/2.0",
        )
        map_widget.pack(fill="both", expand=True, padx=2, pady=2)
        map_widget.set_tile_server(
            "https://a.tile.openstreetmap.org/{z}/{x}/{y}.png",
            max_zoom=19,
        )

        # Default geographical area: Kerala
        map_widget.set_position(10.35, 76.45)
        map_widget.set_zoom(7)

        # Exactly two markers (Worker = Blue, Job = Red), no connecting line/route
        map_widget.set_marker(
            w_lat,
            w_lon,
            text=f"Worker: {worker_label}",
            marker_color_circle="#1d4ed8",
            marker_color_outside="#60a5fa",
            text_color="#1e3a8a",
            font=(FONT_FAMILY, 10, "bold"),
        )
        map_widget.set_marker(
            j_lat,
            j_lon,
            text=f"Job: {job_label}",
            marker_color_circle="#b91c1c",
            marker_color_outside="#f87171",
            text_color="#7f1d1d",
            font=(FONT_FAMILY, 10, "bold"),
        )

        def fit_markers() -> None:
            if not modal.winfo_exists():
                return
            if abs(w_lat - j_lat) < 1e-4 and abs(w_lon - j_lon) < 1e-4:
                map_widget.set_position(w_lat, w_lon)
                map_widget.set_zoom(13)
                return

            min_lat = min(w_lat, j_lat)
            max_lat = max(w_lat, j_lat)
            min_lon = min(w_lon, j_lon)
            max_lon = max(w_lon, j_lon)

            pad_lat = max(0.02, (max_lat - min_lat) * 0.25)
            pad_lon = max(0.02, (max_lon - min_lon) * 0.25)

            map_widget.fit_bounding_box(
                (max_lat + pad_lat, min_lon - pad_lon),
                (min_lat - pad_lat, max_lon + pad_lon),
            )

        def show_kerala_overview() -> None:
            if modal.winfo_exists():
                map_widget.set_position(10.35, 76.45)
                map_widget.set_zoom(7)

        def zoom_in() -> None:
            if modal.winfo_exists():
                map_widget.set_zoom(min(19, int(round(map_widget.zoom)) + 1))

        def zoom_out() -> None:
            if modal.winfo_exists():
                map_widget.set_zoom(max(5, int(round(map_widget.zoom)) - 1))

        # Visible Zoom & Navigation Controls
        ctk.CTkButton(
            btn_box,
            text="+",
            font=FONT_BODY_BOLD,
            width=36,
            height=34,
            fg_color=COLOR_BTN_SECONDARY_BG,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            corner_radius=8,
            command=zoom_in,
        ).pack(side="right", padx=(0, 6))

        ctk.CTkButton(
            btn_box,
            text="-",
            font=FONT_BODY_BOLD,
            width=36,
            height=34,
            fg_color=COLOR_BTN_SECONDARY_BG,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            corner_radius=8,
            command=zoom_out,
        ).pack(side="right", padx=(0, 6))

        ctk.CTkButton(
            btn_box,
            text="Kerala View",
            font=FONT_SMALL_BOLD,
            width=95,
            height=34,
            fg_color=COLOR_BTN_SECONDARY_BG,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            corner_radius=8,
            command=show_kerala_overview,
        ).pack(side="right", padx=(0, 6))

        ctk.CTkButton(
            btn_box,
            text="Fit Both Markers",
            font=FONT_SMALL_BOLD,
            width=115,
            height=34,
            fg_color=COLOR_PRIMARY,
            hover_color=COLOR_PRIMARY_HOVER,
            corner_radius=8,
            command=fit_markers,
        ).pack(side="right", padx=(0, 6))

        # Adjust initial bounding box once widget geometry is realized
        modal.after(120, fit_markers)

    def show_location_picker_modal(
        self,
        location_label: str,
        latitude: Any,
        longitude: Any,
        accuracy: str = "approximate",
        marker_color: str = "blue",
        title: str = "Confirm & Adjust Location",
        on_confirm: Optional[Callable[[str, float, float, str], None]] = None,
    ) -> None:
        """
        Displays an interactive OpenStreetMap confirmation & pin-adjustment modal.
        Users can click anywhere on the map to move the marker, inspect live coordinates,
        and click Confirm Location to save (or Cancel to choose another location).
        """
        try:
            init_lat, init_lon = validate_kerala_coordinates(latitude, longitude)
        except ValueError as e:
            self.show_alert("Invalid Coordinates", str(e), is_error=True)
            return

        state: Dict[str, Any] = {
            "lat": init_lat,
            "lon": init_lon,
            "accuracy": (accuracy or "approximate").lower(),
        }

        modal = self.show_modal(title=title, width=820, height=660)
        modal.minsize(680, 540)

        card = ctk.CTkFrame(
            modal,
            fg_color=COLOR_CARD,
            corner_radius=14,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        card.pack(fill="both", expand=True, padx=14, pady=14)

        # Header Summary & Live Coordinates
        info_box = ctk.CTkFrame(
            card,
            fg_color=COLOR_CARD_ALT,
            corner_radius=10,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        info_box.pack(fill="x", padx=14, pady=(12, 8))

        info_inner = ctk.CTkFrame(info_box, fg_color="transparent")
        info_inner.pack(fill="x", padx=12, pady=10)

        top_row = ctk.CTkFrame(info_inner, fg_color="transparent")
        top_row.pack(fill="x")

        ctk.CTkLabel(
            top_row,
            text=f"📍 {location_label}",
            font=FONT_CARD_TITLE,
            text_color=COLOR_TITLE_TEXT,
        ).pack(side="left")

        acc_colors = {
            "exact": ("#064e3b", "#34d399"),
            "address": ("#0c4a6e", "#38bdf8"),
            "approximate": ("#78350f", "#fbbf24"),
        }
        a_bg, a_fg = acc_colors.get(state["accuracy"], ("#1e293b", "#cbd5e1"))
        acc_badge = ctk.CTkLabel(
            top_row,
            text=f" {format_accuracy_label(state['accuracy']).upper()} ",
            font=FONT_BADGE,
            fg_color=a_bg,
            text_color=a_fg,
            corner_radius=6,
        )
        acc_badge.pack(side="right")

        coord_lbl = ctk.CTkLabel(
            info_inner,
            text=f"Latitude: {init_lat:.6f}   •   Longitude: {init_lon:.6f}",
            font=FONT_BODY_BOLD,
            text_color="#93c5fd",
        )
        coord_lbl.pack(anchor="w", pady=(4, 2))

        hint_lbl = ctk.CTkLabel(
            info_inner,
            text="Click anywhere on the map to move the pin for exact placement, or confirm below.",
            font=FONT_SMALL,
            text_color=COLOR_MUTED_TEXT,
        )
        hint_lbl.pack(anchor="w")

        # Bottom Controls Bar
        btn_box = ctk.CTkFrame(card, fg_color="transparent")
        btn_box.pack(side="bottom", fill="x", padx=14, pady=(6, 12))

        ctk.CTkLabel(
            btn_box,
            text="Click map to move pin • Scroll to zoom • © OpenStreetMap contributors",
            font=FONT_SMALL,
            text_color=COLOR_MUTED_TEXT,
        ).pack(side="left")

        # Map Container
        map_container = ctk.CTkFrame(
            card,
            fg_color="#0f172a",
            corner_radius=10,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        map_container.pack(fill="both", expand=True, padx=14, pady=(0, 6))

        map_widget = TkinterMapView(
            map_container,
            width=760,
            height=410,
            corner_radius=10,
            user_agent="LocalHireDesktopApp/2.0",
        )
        map_widget.pack(fill="both", expand=True, padx=2, pady=2)
        map_widget.set_tile_server(
            "https://a.tile.openstreetmap.org/{z}/{x}/{y}.png",
            max_zoom=19,
        )
        map_widget.set_position(init_lat, init_lon)
        map_widget.set_zoom(14)

        if marker_color == "red":
            c_in, c_out, c_txt = "#b91c1c", "#f87171", "#7f1d1d"
        else:
            c_in, c_out, c_txt = "#1d4ed8", "#60a5fa", "#1e3a8a"

        pin_marker = map_widget.set_marker(
            init_lat,
            init_lon,
            text=location_label,
            marker_color_circle=c_in,
            marker_color_outside=c_out,
            text_color=c_txt,
            font=(FONT_FAMILY, 10, "bold"),
        )

        def update_pin_ui(new_lat: float, new_lon: float, new_acc: str) -> None:
            state["lat"] = new_lat
            state["lon"] = new_lon
            state["accuracy"] = new_acc
            pin_marker.set_position(new_lat, new_lon)
            coord_lbl.configure(text=f"Latitude: {new_lat:.6f}   •   Longitude: {new_lon:.6f}")
            bg_c, fg_c = acc_colors.get(new_acc, ("#1e293b", "#cbd5e1"))
            acc_badge.configure(
                text=f" {format_accuracy_label(new_acc).upper()} ",
                fg_color=bg_c,
                text_color=fg_c,
            )

        def on_map_click(coords: Tuple[float, float]) -> None:
            try:
                v_lat, v_lon = validate_kerala_coordinates(coords[0], coords[1])
            except ValueError as err:
                hint_lbl.configure(text=f"⚠️ {err}", text_color=COLOR_WARNING)
                return
            update_pin_ui(v_lat, v_lon, "exact")
            hint_lbl.configure(
                text="Pin adjusted! Click 'Confirm Location' to save these exact coordinates.",
                text_color=COLOR_SUCCESS,
            )

        map_widget.add_left_click_map_command(on_map_click)

        def confirm_action() -> None:
            try:
                v_lat, v_lon = validate_kerala_coordinates(state["lat"], state["lon"])
            except ValueError as err:
                self.show_alert("Invalid Coordinates", str(err), is_error=True)
                return
            acc_final = state["accuracy"]
            modal.destroy()
            if on_confirm:
                on_confirm(location_label, v_lat, v_lon, acc_final)

        def reset_pin() -> None:
            update_pin_ui(init_lat, init_lon, (accuracy or "approximate").lower())
            map_widget.set_position(init_lat, init_lon)
            map_widget.set_zoom(14)
            hint_lbl.configure(
                text="Pin reset to initial selection. Click map to adjust or confirm below.",
                text_color=COLOR_MUTED_TEXT,
            )

        def zoom_in() -> None:
            if modal.winfo_exists():
                map_widget.set_zoom(min(19, int(round(map_widget.zoom)) + 1))

        def zoom_out() -> None:
            if modal.winfo_exists():
                map_widget.set_zoom(max(5, int(round(map_widget.zoom)) - 1))

        ctk.CTkButton(
            btn_box,
            text="Confirm Location",
            font=FONT_BODY_BOLD,
            width=145,
            height=34,
            fg_color=COLOR_SUCCESS,
            hover_color=COLOR_SUCCESS_HOVER,
            corner_radius=8,
            command=confirm_action,
        ).pack(side="right")

        ctk.CTkButton(
            btn_box,
            text="Cancel",
            font=FONT_BODY_BOLD,
            width=90,
            height=34,
            fg_color=COLOR_BTN_SECONDARY_BG,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            corner_radius=8,
            command=modal.destroy,
        ).pack(side="right", padx=(0, 6))

        ctk.CTkButton(
            btn_box,
            text="+",
            font=FONT_BODY_BOLD,
            width=34,
            height=34,
            fg_color=COLOR_BTN_SECONDARY_BG,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            corner_radius=8,
            command=zoom_in,
        ).pack(side="right", padx=(0, 6))

        ctk.CTkButton(
            btn_box,
            text="-",
            font=FONT_BODY_BOLD,
            width=34,
            height=34,
            fg_color=COLOR_BTN_SECONDARY_BG,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            corner_radius=8,
            command=zoom_out,
        ).pack(side="right", padx=(0, 6))

        ctk.CTkButton(
            btn_box,
            text="Reset Pin",
            font=FONT_SMALL_BOLD,
            width=85,
            height=34,
            fg_color=COLOR_BTN_SECONDARY_BG,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            corner_radius=8,
            command=reset_pin,
        ).pack(side="right", padx=(0, 6))

    @staticmethod
    def load_proof_ctk_image(
        relative_or_abs_path: Optional[str],
        max_size: Tuple[int, int] = (540, 340),
    ) -> Optional[ctk.CTkImage]:
        """Safely loads a payment screenshot proof as a scaled CTkImage, or returns None."""
        if not relative_or_abs_path:
            return None
        full_path = (
            relative_or_abs_path
            if os.path.isabs(relative_or_abs_path)
            else os.path.join(PROJECT_ROOT, relative_or_abs_path)
        )
        if not os.path.exists(full_path):
            return None
        try:
            with Image.open(full_path) as im:
                im = ImageOps.exif_transpose(im).convert("RGB")
                im.thumbnail(max_size, Image.Resampling.LANCZOS)
                w, h = im.size
                return ctk.CTkImage(light_image=im.copy(), dark_image=im.copy(), size=(w, h))
        except Exception:
            return None

    def show_image_preview_modal(
        self,
        title: str,
        image_path: Optional[str],
        subtitle: str = "",
    ) -> None:
        """Opens a modal displaying an uploaded payment screenshot proof."""
        modal = self.show_modal(title=title, width=620, height=520)
        modal.resizable(True, True)

        card = ctk.CTkFrame(
            modal,
            fg_color=COLOR_CARD,
            corner_radius=14,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        card.pack(fill="both", expand=True, padx=16, pady=16)

        btn_box = ctk.CTkFrame(card, fg_color="transparent")
        btn_box.pack(side="bottom", fill="x", padx=16, pady=(8, 14))

        ctk.CTkButton(
            btn_box,
            text="Close",
            font=FONT_BODY_BOLD,
            width=110,
            height=36,
            fg_color=COLOR_BTN_SECONDARY_BG,
            hover_color=COLOR_BTN_SECONDARY_HOVER,
            border_width=1,
            border_color=COLOR_BTN_SECONDARY_BORDER,
            corner_radius=8,
            command=modal.destroy,
        ).pack(side="right")

        if subtitle:
            ctk.CTkLabel(
                card,
                text=subtitle,
                font=FONT_SMALL,
                text_color=COLOR_MUTED_TEXT,
                wraplength=560,
                justify="left",
            ).pack(anchor="w", padx=16, pady=(14, 8))

        img_frame = ctk.CTkFrame(
            card,
            fg_color="#0f172a",
            corner_radius=10,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        img_frame.pack(fill="both", expand=True, padx=16, pady=(6, 4))

        ctk_img = self.load_proof_ctk_image(image_path, max_size=(560, 360))
        if ctk_img is not None:
            lbl = ctk.CTkLabel(img_frame, text="", image=ctk_img)
            lbl.image = ctk_img
            lbl.place(relx=0.5, rely=0.5, anchor="center")
        else:
            self.create_empty_state(
                img_frame,
                title="No Payment Screenshot Uploaded",
                subtitle="No valid payment proof image is attached to this record.",
                icon="🖼️",
            )


if __name__ == "__main__":
    from main import main
    main()
