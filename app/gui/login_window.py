
import tkinter as tk
from tkinter import ttk, messagebox

from app.gui.main_window import HealthcareApp
from app.serviceimpl.auth_service_impl import AuthService
from app.daoimpl.dashboard_dao_impl import DashboardDAOImpl
from app.serviceimpl.dashboard_service_impl import DashboardServiceImpl


class LoginWindow(tk.Tk):

    def __init__(self, healthcare_service):
        super().__init__()

        self.healthcare_service = healthcare_service

        self.auth_service = AuthService(
            healthcare_service.daos["User Admin"]
        )

        # Create Dashboard service
        dashboard_dao = DashboardDAOImpl(
            healthcare_service.daos["Patients"].sf
        )

        self.dashboard_service = DashboardServiceImpl(
            dashboard_dao
        )

        self.title("Healthcare Management - Login")
        self.geometry("420x350")
        self.resizable(False, False)

        self.build_ui()

    def build_ui(self):

        container = ttk.Frame(self, padding=30)
        container.pack(fill="both", expand=True)

        ttk.Label(
            container,
            text="Healthcare Management System",
            font=("Arial", 17, "bold")
        ).pack(pady=(10, 25))

        ttk.Label(
            container,
            text="Username"
        ).pack(anchor="w")

        self.username_entry = ttk.Entry(
            container,
            width=35
        )
        self.username_entry.pack(fill="x", pady=(5, 15))

        ttk.Label(
            container,
            text="Password"
        ).pack(anchor="w")

        self.password_entry = ttk.Entry(
            container,
            width=35,
            show="*"
        )
        self.password_entry.pack(fill="x", pady=(5, 20))

        ttk.Button(
            container,
            text="Login",
            command=self.login
        ).pack(fill="x", pady=5)

        self.password_entry.bind(
            "<Return>",
            lambda event: self.login()
        )

        self.username_entry.focus()

    def login(self):

        username = self.username_entry.get()
        password = self.password_entry.get()

        try:
            user = self.auth_service.login(
                username,
                password
            )

            if user is None:
                messagebox.showerror(
                    "Login Failed",
                    "Incorrect username or password."
                )
                self.password_entry.delete(0, "end")
                return

            messagebox.showinfo(
                "Login Successful",
                f"Welcome, {user.first_name}!"
            )

            self.destroy()

            app = HealthcareApp(
                self.healthcare_service,
                self.dashboard_service
            )
            app.mainloop()

        except Exception as error:
            messagebox.showerror(
                "Login Error",
                str(error)
            )
