
import tkinter as tk
from tkinter import ttk

from app.gui.crud_frame import CRUDFrame
from app.gui.dashboard_frame import DashboardFrame


class HealthcareApp(tk.Tk):

    def __init__(self, service, dashboard_service):

        super().__init__()

        self.service = service
        self.dashboard_service = dashboard_service

        self.title("Healthcare Management System")
        self.geometry("1250x780")
        self.minsize(950, 600)

        # Header
        header = ttk.Frame(self, padding=12)
        header.pack(fill="x")

        ttk.Label(
            header,
            text="Healthcare Management System",
            font=("Arial", 19, "bold")
        ).pack(side="left")

        # Notebook tabs
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=10
        )

        # Dashboard tab
        dashboard_frame = DashboardFrame(
            self.notebook,
            self.dashboard_service
        )

        self.notebook.add(
            dashboard_frame,
            text="Dashboard"
        )

        # Existing CRUD tabs
        for entity_name in self.service.daos:

            if entity_name == "User Admin":
                continue

            frame = CRUDFrame(
                self.notebook,
                self.service,
                entity_name
            )

            self.notebook.add(
                frame,
                text=entity_name
            )
