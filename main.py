"""
Local Hire — Native Desktop Application Entry Point.
Initializes SQLite database, configures CustomTkinter theme, and manages view routing.
"""

import os
import sys
from typing import Any
import customtkinter as ctk

# Ensure project root is on sys.path
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import database
import auth
from views.auth_view import AuthView
from views.worker_view import WorkerView
from views.employer_view import EmployerView
from views.admin_view import AdminView


def _unbind_widget_tree(widget: Any) -> None:
    """Recursively unbinds common interactive events from widget and its children."""
    events = [
        "<FocusIn>",
        "<FocusOut>",
        "<Key>",
        "<KeyPress>",
        "<KeyRelease>",
        "<Button-1>",
        "<Button-2>",
        "<Button-3>",
        "<Motion>",
        "<Enter>",
        "<Leave>",
    ]
    for ev in events:
        try:
            widget.unbind(ev)
        except Exception:
            pass
    try:
        for child in widget.winfo_children():
            _unbind_widget_tree(child)
    except Exception:
        pass


class LocalHireApp(ctk.CTk):
    """Primary application controller for Local Hire."""

    def __init__(self) -> None:
        super().__init__()

        # Appearance & Theme configuration
        ctk.set_appearance_mode("Dark")
        ctk.set_default_color_theme("blue")

        # Window settings
        self.title("Local Hire — Direct Micro-Employment Platform (Kerala)")
        self.geometry("1200x820")
        self.minsize(1020, 700)
        self.configure(fg_color="#0b0f19")

        # Session reference
        self.session = auth.session

        # Main dynamic container frame where views are swapped
        self.container = ctk.CTkFrame(self, fg_color="transparent")
        self.container.pack(fill="both", expand=True)

        self.current_view: ctk.CTkFrame | None = None

        # Route to AuthView on startup
        self.show_auth_view()

    def report_callback_exception(self, exc: Any, val: Any, tb: Any) -> None:
        """Suppresses benign Tkinter TclError caused by async callbacks on destroyed frames."""
        val_str = str(val).lower()
        if "invalid command name" in val_str or "destroy" in val_str:
            return
        super().report_callback_exception(exc, val, tb)

    def clear_container(self) -> None:
        """Destroys current active view cleanly after releasing focus and unbinding events."""
        if self.current_view:
            try:
                self.focus_set()
            except Exception:
                pass
            try:
                self.current_view.pack_forget()
            except Exception:
                pass
            try:
                _unbind_widget_tree(self.current_view)
            except Exception:
                pass
            try:
                self.update_idletasks()
            except Exception:
                pass
            try:
                self.current_view.destroy()
            except Exception:
                pass
            self.current_view = None

    def show_auth_view(self) -> None:
        """Loads the login and registration screen."""
        self.clear_container()
        self.current_view = AuthView(self.container, self)

    def on_login_success(self) -> None:
        """Routes user to their role-specific dashboard following authentication."""
        role = self.session.get_role()
        self.clear_container()

        if role == "worker":
            self.current_view = WorkerView(self.container, self)
        elif role == "employer":
            self.current_view = EmployerView(self.container, self)
        elif role == "admin":
            self.current_view = AdminView(self.container, self)
        else:
            self.show_auth_view()

    def logout(self) -> None:
        """Logs out current user, clears session, and returns to authentication screen."""
        self.session.logout()
        self.show_auth_view()


def main() -> None:
    # 1. Initialize SQLite Database Schema & Seed Data
    try:
        database.init_db()
    except Exception as e:
        print(f"[ERROR] Failed to initialize database: {e}", file=sys.stderr)
        sys.exit(1)

    # 2. Launch Desktop GUI
    app = LocalHireApp()
    app.mainloop()


if __name__ == "__main__":
    main()