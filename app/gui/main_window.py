import tkinter as tk
from tkinter import ttk

from app.gui.crud_frame import CRUDFrame
from app.gui.reports_frame import AppointmentHistoryFrame, ReportsSummaryFrame


class HealthcareApp(tk.Tk):
    """Main multi-tab Presentation Layer window for Riverside Medical Centre."""

    def __init__(self, service, current_user=None):
        super().__init__()

        self.service = service
        self.current_user = current_user
        self.tabs = {}

        self.title("Riverside Medical Centre - Healthcare Management System")
        self.geometry("1280x820")
        self.minsize(980, 640)

        header = ttk.Frame(self, padding=12)
        header.pack(fill="x")

        ttk.Label(
            header,
            text="Riverside Medical Centre — Healthcare Management System",
            font=("Arial", 18, "bold")
        ).pack(side="left")

        if current_user is not None:
            user_label = (
                f"Signed in as: {current_user.first_name} "
                f"{current_user.last_name} ({current_user.username})"
            )
            ttk.Label(
                header,
                text=user_label,
                font=("Arial", 10),
                foreground="#333333"
            ).pack(side="right", padx=(0, 8))

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=10
        )

        # CRUD tabs
        for entity_name in service.daos:
            if entity_name == "User Admin":
                continue

            frame = CRUDFrame(
                self.notebook,
                service,
                entity_name
            )
            self.notebook.add(frame, text=entity_name)
            self.tabs[str(frame)] = frame

        # Appointment History & Search tab
        history_frame = AppointmentHistoryFrame(self.notebook, service)
        self.notebook.add(history_frame, text="Appointment History")
        self.tabs[str(history_frame)] = history_frame

        # Clinic Summaries & Reports tab
        reports_frame = ReportsSummaryFrame(self.notebook, service)
        self.notebook.add(reports_frame, text="Summaries & Reports")
        self.tabs[str(reports_frame)] = reports_frame

        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_changed)

    def _on_tab_changed(self, event):
        selected_tab_id = self.notebook.select()
        frame = self.tabs.get(selected_tab_id)
        if frame is not None and hasattr(frame, "refresh"):
            frame.refresh()
