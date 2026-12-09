import tkinter as tk
from tkinter import ttk

from app.gui.crud_frame import CRUDFrame
from app.gui.reports_frame import AppointmentHistoryFrame, ReportsSummaryFrame
from app.gui.theme import apply_minimal_theme, PALETTE, FONT_FAMILY


class HealthcareApp(tk.Tk):
    """Main multi-tab Presentation Layer window for Riverside Medical Centre."""

    def __init__(self, service, current_user=None):
        super().__init__()

        self.service = service
        self.current_user = current_user
        self.tabs = {}

        self.title("Riverside Medical Centre — Healthcare Management")
        self.geometry("1280x820")
        self.minsize(980, 640)

        apply_minimal_theme(self)

        # Clean top header bar
        header = ttk.Frame(self, style="Surface.TFrame", padding=(20, 14))
        header.pack(fill="x")

        left_header = ttk.Frame(header, style="Surface.TFrame")
        left_header.pack(side="left")

        ttk.Label(
            left_header,
            text="Riverside Medical Centre",
            style="Title.TLabel",
        ).pack(anchor="w")

        ttk.Label(
            left_header,
            text="Patient, Staff, Appointment & Clinical Record Management",
            style="SurfaceMuted.TLabel",
        ).pack(anchor="w", pady=(1, 0))

        if current_user is not None:
            user_badge = tk.Label(
                header,
                text=f"  {current_user.first_name} {current_user.last_name} (@{current_user.username})  ",
                bg=PALETTE["table_header"],
                fg=PALETTE["text"],
                font=(FONT_FAMILY, 9),
                padx=8,
                pady=4,
            )
            user_badge.pack(side="right", anchor="center")

        # Hairline divider under header
        tk.Frame(self, height=1, bg=PALETTE["border"]).pack(fill="x")

        # Main workspace
        body = ttk.Frame(self, padding=(14, 12, 14, 10))
        body.pack(fill="both", expand=True)

        self.notebook = ttk.Notebook(body)
        self.notebook.pack(fill="both", expand=True)

        for entity_name in service.daos:
            if entity_name == "User Admin":
                continue

            frame = CRUDFrame(self.notebook, service, entity_name)
            self.notebook.add(frame, text=entity_name)
            self.tabs[str(frame)] = frame

        history_frame = AppointmentHistoryFrame(self.notebook, service)
        self.notebook.add(history_frame, text="Appointment History")
        self.tabs[str(history_frame)] = history_frame

        reports_frame = ReportsSummaryFrame(self.notebook, service)
        self.notebook.add(reports_frame, text="Summaries & Reports")
        self.tabs[str(reports_frame)] = reports_frame

        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_changed)

    def _on_tab_changed(self, event):
        selected_tab_id = self.notebook.select()
        frame = self.tabs.get(selected_tab_id)
        if frame is not None and hasattr(frame, "refresh"):
            frame.refresh()
