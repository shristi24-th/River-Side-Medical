import tkinter as tk
from tkinter import ttk, messagebox

from app.gui.main_window import HealthcareApp
from app.gui.theme import apply_minimal_theme, PALETTE, FONT_FAMILY
from app.serviceimpl.auth_service_impl import AuthService


class LoginWindow(tk.Tk):
    """Minimalist login screen for Riverside Medical Centre."""

    def __init__(self, healthcare_service):
        super().__init__()

        self.healthcare_service = healthcare_service
        self.auth_service = AuthService(
            healthcare_service.daos["User Admin"]
        )

        self.title("Riverside Medical Centre — Sign In")
        self.geometry("440x400")
        self.resizable(False, False)

        apply_minimal_theme(self)
        self.build_ui()

    def build_ui(self):
        outer = ttk.Frame(self, padding=28)
        outer.pack(fill="both", expand=True)

        card = tk.Frame(
            outer,
            bg=PALETTE["surface"],
            highlightbackground=PALETTE["border"],
            highlightthickness=1,
            padx=28,
            pady=26,
        )
        card.pack(fill="both", expand=True)

        ttk.Label(
            card,
            text="Riverside Medical",
            style="Title.TLabel",
        ).pack(anchor="w")

        ttk.Label(
            card,
            text="Sign in to access clinical and administrative records",
            style="SurfaceMuted.TLabel",
        ).pack(anchor="w", pady=(2, 22))

        ttk.Label(
            card,
            text="Username",
            style="Surface.TLabel",
        ).pack(anchor="w", pady=(0, 4))

        self.username_entry = ttk.Entry(card, width=34)
        self.username_entry.pack(fill="x", pady=(0, 14))

        ttk.Label(
            card,
            text="Password",
            style="Surface.TLabel",
        ).pack(anchor="w", pady=(0, 4))

        self.password_entry = ttk.Entry(card, width=34, show="•")
        self.password_entry.pack(fill="x", pady=(0, 22))

        ttk.Button(
            card,
            text="Sign In",
            style="Accent.TButton",
            command=self.login,
        ).pack(fill="x")

        self.password_entry.bind("<Return>", lambda event: self.login())
        self.username_entry.focus()

    def login(self):
        username = self.username_entry.get()
        password = self.password_entry.get()

        try:
            user = self.auth_service.login(username, password)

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

            app = HealthcareApp(self.healthcare_service, current_user=user)
            app.mainloop()

        except Exception as error:
            messagebox.showerror("Login Error", str(error))
