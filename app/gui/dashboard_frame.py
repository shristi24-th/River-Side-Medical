
from tkinter import ttk, messagebox


class DashboardFrame(ttk.Frame):

    def __init__(self, parent, dashboard_service):

        super().__init__(parent, padding=15)

        self.dashboard_service = dashboard_service

        self.build_ui()
        self.load_dashboard()

    def build_ui(self):

        # Heading
        heading = ttk.Frame(self)
        heading.pack(fill="x", pady=10)

        ttk.Label(
            heading,
            text="Dashboard Overview",
            font=("Arial", 20, "bold")
        ).pack(side="left")

        ttk.Button(
            heading,
            text="Refresh",
            command=self.load_dashboard
        ).pack(side="right")

        # Summary cards
        cards = ttk.Frame(self)
        cards.pack(fill="x", pady=15)

        self.card_values = {}

        card_names = [
            ("Total Patients", "patients"),
            ("Active Staff", "staff"),
            ("Active Services", "services"),
            ("Appointments", "appointments")
        ]

        for index, (title, key) in enumerate(card_names):

            card = ttk.LabelFrame(
                cards,
                text=title,
                padding=15
            )

            card.grid(
                row=0,
                column=index,
                padx=5,
                sticky="nsew"
            )

            value = ttk.Label(
                card,
                text="0",
                font=("Arial", 22, "bold")
            )

            value.pack()

            self.card_values[key] = value

            cards.columnconfigure(index, weight=1)

        # Appointments by status
        status_frame = ttk.LabelFrame(
            self,
            text="Appointments by Status",
            padding=10
        )

        status_frame.pack(
            fill="both",
            expand=True,
            pady=10
        )

        self.status_table = self.create_table(
            status_frame,
            ("status", "total"),
            ("Status", "Total")
        )

        # Appointments by service
        service_frame = ttk.LabelFrame(
            self,
            text="Appointments by Service",
            padding=10
        )

        service_frame.pack(
            fill="both",
            expand=True,
            pady=10
        )

        self.service_table = self.create_table(
            service_frame,
            ("service", "total"),
            ("Service", "Appointments")
        )

        # Upcoming appointments
        upcoming_frame = ttk.LabelFrame(
            self,
            text="Upcoming Appointments",
            padding=10
        )

        upcoming_frame.pack(
            fill="both",
            expand=True,
            pady=10
        )

        self.upcoming_table = self.create_table(
            upcoming_frame,
            ("id", "date", "patient", "staff", "service", "status"),
            ("ID", "Date", "Patient", "Staff", "Service", "Status")
        )

        # Busy services
        busy_frame = ttk.LabelFrame(
            self,
            text="Busy Services (More Than 5 Appointments)",
            padding=10
        )

        busy_frame.pack(
            fill="both",
            expand=True,
            pady=10
        )

        self.busy_table = self.create_table(
            busy_frame,
            ("service", "total"),
            ("Service", "Appointments")
        )

    def create_table(self, parent, columns, headings):

        table = ttk.Treeview(
            parent,
            columns=columns,
            show="headings",
            height=5
        )

        for column, heading in zip(columns, headings):

            table.heading(column, text=heading)
            table.column(column, width=130, anchor="center")

        table.pack(fill="both", expand=True)

        return table

    def clear_table(self, table):

        for item in table.get_children():
            table.delete(item)

    def load_dashboard(self):

        try:

            data = self.dashboard_service.get_dashboard_data()

            # Summary
            for key, value in data["summary"].items():

                self.card_values[key].config(
                    text=str(value)
                )

            # Status
            self.clear_table(self.status_table)

            for item in data["status"]:

                self.status_table.insert(
                    "",
                    "end",
                    values=(item["status"], item["total"])
                )

            # Services
            self.clear_table(self.service_table)

            for item in data["services"]:

                self.service_table.insert(
                    "",
                    "end",
                    values=(item["service"], item["total"])
                )

            # Upcoming appointments
            self.clear_table(self.upcoming_table)

            for item in data["upcoming"]:

                self.upcoming_table.insert(
                    "",
                    "end",
                    values=(
                        item["appointment_id"],
                        item["date"],
                        item["patient"],
                        item["staff"],
                        item["service"],
                        item["status"]
                    )
                )

            # Busy services
            self.clear_table(self.busy_table)

            for item in data["busy_services"]:

                self.busy_table.insert(
                    "",
                    "end",
                    values=(item["service"], item["total"])
                )

        except Exception as error:

            messagebox.showerror(
                "Dashboard Error",
                str(error)
            )
