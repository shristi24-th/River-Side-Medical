import tkinter as tk
from tkinter import ttk, messagebox


class AppointmentHistoryFrame(ttk.Frame):
    """Joined appointment history, search, filtering, sorting, and clinical record viewer."""

    SORT_OPTIONS = {
        "Date (Newest First)": "date_desc",
        "Date (Oldest First)": "date_asc",
        "Patient Name (A-Z)": "patient_asc",
        "Service Fee (High-Low)": "fee_desc",
    }

    def __init__(self, parent, service):
        super().__init__(parent, padding=10)
        self.service = service
        self.patient_map = {}
        self.rows_by_id = {}

        self.patient_var = tk.StringVar(value="All Patients")
        self.status_var = tk.StringVar(value="All")
        self.search_var = tk.StringVar()
        self.sort_var = tk.StringVar(value="Date (Newest First)")
        self.count_var = tk.StringVar(value="")

        self._build_filters()
        self._build_table()
        self._build_detail_panel()
        self.refresh()

    def _build_filters(self):
        filter_frame = ttk.LabelFrame(
            self,
            text="Search & Filter Appointment History (Multi-Table JOIN + ORDER BY)",
            padding=10,
        )
        filter_frame.pack(fill="x", pady=(0, 8))

        ttk.Label(filter_frame, text="Patient:").grid(row=0, column=0, sticky="w", padx=4, pady=4)
        self.patient_combo = ttk.Combobox(
            filter_frame,
            textvariable=self.patient_var,
            state="readonly",
            width=26,
        )
        self.patient_combo.grid(row=0, column=1, sticky="ew", padx=4, pady=4)

        ttk.Label(filter_frame, text="Status:").grid(row=0, column=2, sticky="w", padx=4, pady=4)
        self.status_combo = ttk.Combobox(
            filter_frame,
            textvariable=self.status_var,
            values=["All", "Scheduled", "Confirmed", "Completed", "Cancelled", "No-show"],
            state="readonly",
            width=16,
        )
        self.status_combo.grid(row=0, column=3, sticky="ew", padx=4, pady=4)

        ttk.Label(filter_frame, text="Sort By:").grid(row=0, column=4, sticky="w", padx=4, pady=4)
        self.sort_combo = ttk.Combobox(
            filter_frame,
            textvariable=self.sort_var,
            values=list(self.SORT_OPTIONS.keys()),
            state="readonly",
            width=22,
        )
        self.sort_combo.grid(row=0, column=5, sticky="ew", padx=4, pady=4)

        ttk.Label(filter_frame, text="Keyword:").grid(row=1, column=0, sticky="w", padx=4, pady=4)
        keyword_entry = ttk.Entry(filter_frame, textvariable=self.search_var, width=32)
        keyword_entry.grid(row=1, column=1, columnspan=3, sticky="ew", padx=4, pady=4)
        keyword_entry.bind("<Return>", lambda event: self.refresh())

        btn_frame = ttk.Frame(filter_frame)
        btn_frame.grid(row=1, column=4, columnspan=2, sticky="e", padx=4, pady=4)
        ttk.Button(btn_frame, text="Apply Filter", command=self.refresh).pack(side="left", padx=3)
        ttk.Button(btn_frame, text="Reset", command=self.reset_filters).pack(side="left", padx=3)

        for col in (1, 3, 5):
            filter_frame.columnconfigure(col, weight=1)

    def _build_table(self):
        table_frame = ttk.Frame(self)
        table_frame.pack(fill="both", expand=True, pady=(0, 8))
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        columns = (
            "appointment_id",
            "date",
            "time",
            "status",
            "patient",
            "staff",
            "service",
            "fee",
            "follow_up",
            "previous_id",
        )
        headings = {
            "appointment_id": "Appointment ID",
            "date": "Date",
            "time": "Time",
            "status": "Status",
            "patient": "Patient",
            "staff": "Staff",
            "service": "Service",
            "fee": "Fee",
            "follow_up": "Follow-Up?",
            "previous_id": "Prev Apt ID",
        }

        self.tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            height=12,
        )
        for col in columns:
            self.tree.heading(col, text=headings[col])
            width = 160 if col in ("patient", "staff", "service") else 105
            self.tree.column(col, width=width, minwidth=80, anchor="center")

        v_scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        h_scroll = ttk.Scrollbar(table_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        v_scroll.grid(row=0, column=1, sticky="ns")
        h_scroll.grid(row=1, column=0, sticky="ew")

        self.tree.bind("<<TreeviewSelect>>", self._on_select_row)

    def _build_detail_panel(self):
        detail_frame = ttk.LabelFrame(
            self,
            text="Selected Appointment Record (Reason, Outcome & Administrative Notes)",
            padding=8,
        )
        detail_frame.pack(fill="x", pady=(0, 4))

        self.detail_text = tk.Text(detail_frame, height=5, wrap="word", state="disabled")
        self.detail_text.pack(fill="x", expand=True)

        ttk.Label(self, textvariable=self.count_var, anchor="w", foreground="#444444").pack(
            fill="x"
        )

    def reset_filters(self):
        self.patient_var.set("All Patients")
        self.status_var.set("All")
        self.search_var.set("")
        self.sort_var.set("Date (Newest First)")
        self.refresh()

    def _reload_patient_options(self):
        patients = self.service.get_all("Patients")
        self.patient_map = {"All Patients": None}
        for p in patients:
            label = f"{p.first_name} {p.last_name} ({p.patient_id})"
            self.patient_map[label] = p.patient_id
        self.patient_combo["values"] = list(self.patient_map.keys())
        if self.patient_var.get() not in self.patient_map:
            self.patient_var.set("All Patients")

    def refresh(self):
        self._reload_patient_options()

        for item in self.tree.get_children():
            self.tree.delete(item)
        self.rows_by_id.clear()
        self._set_detail_text("Select an appointment above to inspect outcome and notes.")

        try:
            selected_patient_id = self.patient_map.get(self.patient_var.get())
            sort_key = self.SORT_OPTIONS.get(self.sort_var.get(), "date_desc")
            rows = self.service.get_detailed_appointments(
                search_text=self.search_var.get().strip(),
                status=self.status_var.get(),
                patient_id=selected_patient_id,
                sort_by=sort_key,
            )

            for row in rows:
                aid = row["appointment_id"]
                self.rows_by_id[aid] = row
                self.tree.insert(
                    "",
                    "end",
                    iid=aid,
                    values=(
                        aid,
                        row["appointment_date"],
                        row["appointment_time"],
                        row["status"],
                        f"{row['patient_first_name']} {row['patient_last_name']} ({row['patient_id']})",
                        f"{row['staff_first_name']} {row['staff_last_name']}",
                        row["service_name"],
                        f"{row['fee']:.2f}",
                        "Yes" if row["follow_up_required"] else "No",
                        row["previous_appointment_id"] or "-",
                    ),
                )

            self.count_var.set(f"Appointment History: showing {len(rows)} matching record(s).")
        except Exception as error:
            messagebox.showerror("Error", f"Could not load appointment history:\n{error}")

    def _on_select_row(self, event):
        selection = self.tree.selection()
        if not selection:
            return
        row = self.rows_by_id.get(selection[0])
        if not row:
            return
        details = (
            f"Appointment: {row['appointment_id']} | Date/Time: {row['appointment_date']} {row['appointment_time']} | Status: {row['status']}\n"
            f"Reason for Visit: {row['reason_for_visit']}\n"
            f"Outcome: {row['outcome'] or 'Not recorded'}\n"
            f"Administrative Notes: {row['administrative_notes'] or 'None'}\n"
            f"Follow-up Required: {'Yes' if row['follow_up_required'] else 'No'} | "
            f"Previous Appointment: {row['previous_appointment_id'] or 'None'} | "
            f"Next Appointment: {row['next_appointment_date'] or 'None'}"
        )
        self._set_detail_text(details)

    def _set_detail_text(self, text_value: str):
        self.detail_text.configure(state="normal")
        self.detail_text.delete("1.0", "end")
        self.detail_text.insert("1.0", text_value)
        self.detail_text.configure(state="disabled")


class ReportsSummaryFrame(ttk.Frame):
    """Clinic-wide aggregate KPIs and GROUP BY / HAVING summary tables."""

    def __init__(self, parent, service):
        super().__init__(parent, padding=10)
        self.service = service
        self.min_staff_apts_var = tk.IntVar(value=0)
        self.min_service_apts_var = tk.IntVar(value=0)
        self.kpi_vars = {}

        self._build_kpis()
        self._build_summary_tables()
        self.refresh()

    def _build_kpis(self):
        top = ttk.LabelFrame(
            self,
            text="Clinic Summary Metrics (SQL Aggregate Queries: COUNT, SUM, AVG, MIN, MAX)",
            padding=10,
        )
        top.pack(fill="x", pady=(0, 8))

        fields = [
            ("total_patients", "Total Patients"),
            ("active_staff", "Active Staff"),
            ("active_services", "Active Services"),
            ("total_appointments", "Total Appointments"),
            ("completed_appointments", "Completed"),
            ("upcoming_appointments", "Upcoming"),
            ("missed_or_cancelled", "Cancelled / No-show"),
            ("follow_ups_required", "Follow-ups Flagged"),
            ("completed_revenue", "Completed Revenue"),
            ("avg_booked_fee", "Avg Service Fee"),
            ("min_booked_fee", "Min Service Fee"),
            ("max_booked_fee", "Max Service Fee"),
        ]

        for idx, (key, title) in enumerate(fields):
            var = tk.StringVar(value="0")
            self.kpi_vars[key] = var
            card = ttk.Frame(top, padding=6, relief="groove")
            card.grid(row=idx // 4, column=idx % 4, sticky="ew", padx=5, pady=4)
            ttk.Label(card, text=title, font=("Arial", 9)).pack(anchor="w")
            ttk.Label(card, textvariable=var, font=("Arial", 13, "bold")).pack(anchor="w")
            top.columnconfigure(idx % 4, weight=1)

        ttk.Button(top, text="Refresh All Summaries", command=self.refresh).grid(
            row=3, column=0, columnspan=4, sticky="e", padx=5, pady=(6, 0)
        )

    def _build_summary_tables(self):
        container = ttk.Frame(self)
        container.pack(fill="both", expand=True)
        container.columnconfigure(0, weight=1)
        container.columnconfigure(1, weight=1)
        container.rowconfigure(0, weight=1)
        container.rowconfigure(1, weight=1)

        # 1. Staff Workload (GROUP BY + HAVING)
        staff_box = ttk.LabelFrame(
            container,
            text="Staff Workload & Revenue (GROUP BY staff_id + HAVING)",
            padding=8,
        )
        staff_box.grid(row=0, column=0, sticky="nsew", padx=(0, 5), pady=(0, 5))

        staff_ctrl = ttk.Frame(staff_box)
        staff_ctrl.pack(fill="x", pady=(0, 4))
        ttk.Label(staff_ctrl, text="HAVING Total Appointments >=").pack(side="left")
        ttk.Spinbox(
            staff_ctrl,
            from_=0,
            to=100,
            textvariable=self.min_staff_apts_var,
            width=6,
            command=self.refresh,
        ).pack(side="left", padx=6)
        ttk.Button(staff_ctrl, text="Filter", command=self.refresh).pack(side="left")

        self.staff_tree = self._create_tree(
            staff_box,
            columns=("staff_id", "staff_name", "total_appointments", "completed_count", "completed_revenue"),
            headings={
                "staff_id": "Staff ID",
                "staff_name": "Staff Name",
                "total_appointments": "Total Apts",
                "completed_count": "Completed",
                "completed_revenue": "Revenue",
            },
        )

        # 2. Service Utilisation (GROUP BY + HAVING)
        svc_box = ttk.LabelFrame(
            container,
            text="Service Utilisation & Revenue (GROUP BY service_id + HAVING)",
            padding=8,
        )
        svc_box.grid(row=0, column=1, sticky="nsew", padx=(5, 0), pady=(0, 5))

        svc_ctrl = ttk.Frame(svc_box)
        svc_ctrl.pack(fill="x", pady=(0, 4))
        ttk.Label(svc_ctrl, text="HAVING Total Bookings >=").pack(side="left")
        ttk.Spinbox(
            svc_ctrl,
            from_=0,
            to=100,
            textvariable=self.min_service_apts_var,
            width=6,
            command=self.refresh,
        ).pack(side="left", padx=6)
        ttk.Button(svc_ctrl, text="Filter", command=self.refresh).pack(side="left")

        self.service_tree = self._create_tree(
            svc_box,
            columns=("service_id", "service_name", "fee", "total_bookings", "pending_bookings", "completed_revenue"),
            headings={
                "service_id": "Service ID",
                "service_name": "Service",
                "fee": "Fee",
                "total_bookings": "Bookings",
                "pending_bookings": "Pending",
                "completed_revenue": "Revenue",
            },
        )

        # 3. Appointment Status Breakdown (GROUP BY status)
        status_box = ttk.LabelFrame(
            container,
            text="Appointment Status Distribution (GROUP BY status)",
            padding=8,
        )
        status_box.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=(5, 0))

        self.status_tree = self._create_tree(
            status_box,
            columns=("status", "count", "total_fee_value"),
            headings={
                "status": "Appointment Status",
                "count": "Count",
                "total_fee_value": "Total Associated Service Value",
            },
            height=5,
        )

    @staticmethod
    def _create_tree(parent, columns, headings, height=7):
        tree = ttk.Treeview(parent, columns=columns, show="headings", height=height)
        for col in columns:
            tree.heading(col, text=headings[col])
            tree.column(col, width=120, minwidth=80, anchor="center")
        scroll = ttk.Scrollbar(parent, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        return tree

    @staticmethod
    def _clear_tree(tree):
        for item in tree.get_children():
            tree.delete(item)

    def refresh(self):
        try:
            kpis = self.service.get_clinic_kpis()
            for key, var in self.kpi_vars.items():
                val = kpis.get(key, 0) or 0
                if "revenue" in key or "fee" in key:
                    var.set(f"{float(val):.2f}")
                else:
                    var.set(str(int(val)))

            self._clear_tree(self.staff_tree)
            for row in self.service.get_staff_workload_summary(self.min_staff_apts_var.get()):
                self.staff_tree.insert(
                    "",
                    "end",
                    values=(
                        row["staff_id"],
                        row["staff_name"],
                        row["total_appointments"],
                        row["completed_count"],
                        f"{float(row['completed_revenue']):.2f}",
                    ),
                )

            self._clear_tree(self.service_tree)
            for row in self.service.get_service_utilisation_summary(
                self.min_service_apts_var.get()
            ):
                self.service_tree.insert(
                    "",
                    "end",
                    values=(
                        row["service_id"],
                        row["service_name"],
                        f"{float(row['fee']):.2f}",
                        row["total_bookings"],
                        row["pending_bookings"],
                        f"{float(row['completed_revenue']):.2f}",
                    ),
                )

            self._clear_tree(self.status_tree)
            for row in self.service.get_status_breakdown():
                self.status_tree.insert(
                    "",
                    "end",
                    values=(
                        row["status"],
                        row["count"],
                        f"{float(row['total_fee_value']):.2f}",
                    ),
                )
        except Exception as error:
            messagebox.showerror("Report Error", f"Could not load summary reports:\n{error}")
