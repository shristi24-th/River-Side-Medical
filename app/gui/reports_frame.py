import tkinter as tk
from tkinter import ttk, messagebox

from app.gui.theme import PALETTE, FONT_FAMILY


class AppointmentHistoryFrame(ttk.Frame):
    """Minimalist appointment history viewer with multi-table JOIN search, filter, and sort."""

    SORT_OPTIONS = {
        "Date (Newest First)": "date_desc",
        "Date (Oldest First)": "date_asc",
        "Patient Name (A-Z)": "patient_asc",
        "Service Fee (High-Low)": "fee_desc",
    }

    def __init__(self, parent, service):
        super().__init__(parent, padding=12)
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
            text=" Filter & Search Appointments ",
            padding=(14, 10),
        )
        filter_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(filter_frame, text="Patient", style="Surface.TLabel").grid(
            row=0, column=0, sticky="w", padx=6, pady=4
        )
        self.patient_combo = ttk.Combobox(
            filter_frame,
            textvariable=self.patient_var,
            state="readonly",
            width=26,
        )
        self.patient_combo.grid(row=0, column=1, sticky="ew", padx=6, pady=4)

        ttk.Label(filter_frame, text="Status", style="Surface.TLabel").grid(
            row=0, column=2, sticky="w", padx=6, pady=4
        )
        self.status_combo = ttk.Combobox(
            filter_frame,
            textvariable=self.status_var,
            values=["All", "Scheduled", "Confirmed", "Completed", "Cancelled", "No-show"],
            state="readonly",
            width=16,
        )
        self.status_combo.grid(row=0, column=3, sticky="ew", padx=6, pady=4)

        ttk.Label(filter_frame, text="Sort By", style="Surface.TLabel").grid(
            row=0, column=4, sticky="w", padx=6, pady=4
        )
        self.sort_combo = ttk.Combobox(
            filter_frame,
            textvariable=self.sort_var,
            values=list(self.SORT_OPTIONS.keys()),
            state="readonly",
            width=22,
        )
        self.sort_combo.grid(row=0, column=5, sticky="ew", padx=6, pady=4)

        ttk.Label(filter_frame, text="Keyword", style="Surface.TLabel").grid(
            row=1, column=0, sticky="w", padx=6, pady=4
        )
        keyword_entry = ttk.Entry(filter_frame, textvariable=self.search_var, width=32)
        keyword_entry.grid(row=1, column=1, columnspan=3, sticky="ew", padx=6, pady=4)
        keyword_entry.bind("<Return>", lambda event: self.refresh())

        btn_frame = ttk.Frame(filter_frame, style="Surface.TFrame")
        btn_frame.grid(row=1, column=4, columnspan=2, sticky="e", padx=6, pady=4)
        ttk.Button(
            btn_frame,
            text="Apply Filter",
            style="Accent.TButton",
            command=self.refresh,
        ).pack(side="left", padx=(0, 6))
        ttk.Button(btn_frame, text="Reset", command=self.reset_filters).pack(side="left")

        for col in (1, 3, 5):
            filter_frame.columnconfigure(col, weight=1)

    def _build_table(self):
        table_frame = ttk.Frame(self)
        table_frame.pack(fill="both", expand=True, pady=(0, 10))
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
            "follow_up": "Follow-Up",
            "previous_id": "Prev Apt",
        }

        self.tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            height=12,
        )
        for col in columns:
            self.tree.heading(col, text=headings[col])
            width = 165 if col in ("patient", "staff", "service") else 100
            self.tree.column(col, width=width, minwidth=80, anchor="center")

        self.tree.tag_configure("odd", background=PALETTE["surface_alt"])
        self.tree.tag_configure("even", background=PALETTE["surface"])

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
            text=" Appointment Record Notes ",
            padding=(12, 8),
        )
        detail_frame.pack(fill="x", pady=(0, 4))

        self.detail_text = tk.Text(
            detail_frame,
            height=5,
            wrap="word",
            state="disabled",
            bg=PALETTE["surface_alt"],
            fg=PALETTE["text"],
            font=(FONT_FAMILY, 10),
            relief="flat",
            padx=10,
            pady=8,
            highlightthickness=0,
        )
        self.detail_text.pack(fill="x", expand=True)

        ttk.Label(self, textvariable=self.count_var, anchor="w", style="Muted.TLabel").pack(
            fill="x", pady=(2, 0)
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
        self._set_detail_text("Select an appointment row to view outcome and administrative notes.")

        try:
            selected_patient_id = self.patient_map.get(self.patient_var.get())
            sort_key = self.SORT_OPTIONS.get(self.sort_var.get(), "date_desc")
            rows = self.service.get_detailed_appointments(
                search_text=self.search_var.get().strip(),
                status=self.status_var.get(),
                patient_id=selected_patient_id,
                sort_by=sort_key,
            )

            for index, row in enumerate(rows):
                aid = row["appointment_id"]
                self.rows_by_id[aid] = row
                tag = "odd" if index % 2 else "even"
                self.tree.insert(
                    "",
                    "end",
                    iid=aid,
                    tags=(tag,),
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

            self.count_var.set(f"Appointment History: {len(rows)} matching record(s).")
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
            f"Appointment {row['appointment_id']}  •  {row['appointment_date']} {row['appointment_time']}  •  {row['status']}\n"
            f"Reason: {row['reason_for_visit']}\n"
            f"Outcome: {row['outcome'] or 'Not recorded'}\n"
            f"Admin Notes: {row['administrative_notes'] or 'None'}\n"
            f"Follow-up Required: {'Yes' if row['follow_up_required'] else 'No'}  |  "
            f"Previous: {row['previous_appointment_id'] or 'None'}  |  "
            f"Next Date: {row['next_appointment_date'] or 'None'}"
        )
        self._set_detail_text(details)

    def _set_detail_text(self, text_value: str):
        self.detail_text.configure(state="normal")
        self.detail_text.delete("1.0", "end")
        self.detail_text.insert("1.0", text_value)
        self.detail_text.configure(state="disabled")


class ReportsSummaryFrame(ttk.Frame):
    """Minimalist clinic-wide aggregate KPIs and GROUP BY / HAVING summary views."""

    def __init__(self, parent, service):
        super().__init__(parent, padding=12)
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
            text=" Clinic Overview ",
            padding=(12, 10),
        )
        top.pack(fill="x", pady=(0, 10))

        fields = [
            ("total_patients", "Patients"),
            ("active_staff", "Active Staff"),
            ("active_services", "Active Services"),
            ("total_appointments", "Appointments"),
            ("completed_appointments", "Completed"),
            ("upcoming_appointments", "Upcoming"),
            ("missed_or_cancelled", "Cancelled / No-show"),
            ("follow_ups_required", "Follow-ups"),
            ("completed_revenue", "Completed Revenue"),
            ("avg_booked_fee", "Avg Service Fee"),
            ("min_booked_fee", "Min Service Fee"),
            ("max_booked_fee", "Max Service Fee"),
        ]

        for idx, (key, title) in enumerate(fields):
            var = tk.StringVar(value="0")
            self.kpi_vars[key] = var
            card = tk.Frame(
                top,
                bg=PALETTE["surface_alt"],
                highlightbackground=PALETTE["border"],
                highlightthickness=1,
                padx=12,
                pady=8,
            )
            card.grid(row=idx // 4, column=idx % 4, sticky="ew", padx=5, pady=4)

            tk.Label(
                card,
                text=title.upper(),
                bg=PALETTE["surface_alt"],
                fg=PALETTE["muted"],
                font=(FONT_FAMILY, 8, "bold"),
            ).pack(anchor="w")

            val_color = PALETTE["accent"] if key == "completed_revenue" else PALETTE["text"]
            tk.Label(
                card,
                textvariable=var,
                bg=PALETTE["surface_alt"],
                fg=val_color,
                font=(FONT_FAMILY, 14, "bold"),
            ).pack(anchor="w", pady=(2, 0))

            top.columnconfigure(idx % 4, weight=1)

        ttk.Button(
            top,
            text="Refresh Summaries",
            style="Accent.TButton",
            command=self.refresh,
        ).grid(row=3, column=0, columnspan=4, sticky="e", padx=5, pady=(8, 0))

    def _build_summary_tables(self):
        container = ttk.Frame(self)
        container.pack(fill="both", expand=True)
        container.columnconfigure(0, weight=1)
        container.columnconfigure(1, weight=1)
        container.rowconfigure(0, weight=1)
        container.rowconfigure(1, weight=1)

        staff_box = ttk.LabelFrame(
            container,
            text=" Staff Workload & Revenue ",
            padding=10,
        )
        staff_box.grid(row=0, column=0, sticky="nsew", padx=(0, 6), pady=(0, 6))

        staff_ctrl = ttk.Frame(staff_box, style="Surface.TFrame")
        staff_ctrl.pack(fill="x", pady=(0, 6))
        ttk.Label(staff_ctrl, text="Min Appointments:", style="SurfaceMuted.TLabel").pack(side="left")
        ttk.Spinbox(
            staff_ctrl,
            from_=0,
            to=100,
            textvariable=self.min_staff_apts_var,
            width=6,
            command=self.refresh,
        ).pack(side="left", padx=8)
        ttk.Button(staff_ctrl, text="Apply", command=self.refresh).pack(side="left")

        self.staff_tree = self._create_tree(
            staff_box,
            columns=("staff_id", "staff_name", "total_appointments", "completed_count", "completed_revenue"),
            headings={
                "staff_id": "Staff ID",
                "staff_name": "Staff Name",
                "total_appointments": "Total",
                "completed_count": "Completed",
                "completed_revenue": "Revenue",
            },
        )

        svc_box = ttk.LabelFrame(
            container,
            text=" Service Utilisation & Revenue ",
            padding=10,
        )
        svc_box.grid(row=0, column=1, sticky="nsew", padx=(6, 0), pady=(0, 6))

        svc_ctrl = ttk.Frame(svc_box, style="Surface.TFrame")
        svc_ctrl.pack(fill="x", pady=(0, 6))
        ttk.Label(svc_ctrl, text="Min Bookings:", style="SurfaceMuted.TLabel").pack(side="left")
        ttk.Spinbox(
            svc_ctrl,
            from_=0,
            to=100,
            textvariable=self.min_service_apts_var,
            width=6,
            command=self.refresh,
        ).pack(side="left", padx=8)
        ttk.Button(svc_ctrl, text="Apply", command=self.refresh).pack(side="left")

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

        status_box = ttk.LabelFrame(
            container,
            text=" Appointment Status Breakdown ",
            padding=10,
        )
        status_box.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=(6, 0))

        self.status_tree = self._create_tree(
            status_box,
            columns=("status", "count", "total_fee_value"),
            headings={
                "status": "Status",
                "count": "Appointments",
                "total_fee_value": "Associated Service Value",
            },
            height=5,
        )

    @staticmethod
    def _create_tree(parent, columns, headings, height=7):
        tree = ttk.Treeview(parent, columns=columns, show="headings", height=height)
        for col in columns:
            tree.heading(col, text=headings[col])
            tree.column(col, width=120, minwidth=80, anchor="center")
        tree.tag_configure("odd", background=PALETTE["surface_alt"])
        tree.tag_configure("even", background=PALETTE["surface"])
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
            for idx, row in enumerate(self.service.get_staff_workload_summary(self.min_staff_apts_var.get())):
                self.staff_tree.insert(
                    "",
                    "end",
                    tags=("odd" if idx % 2 else "even",),
                    values=(
                        row["staff_id"],
                        row["staff_name"],
                        row["total_appointments"],
                        row["completed_count"],
                        f"{float(row['completed_revenue']):.2f}",
                    ),
                )

            self._clear_tree(self.service_tree)
            for idx, row in enumerate(
                self.service.get_service_utilisation_summary(self.min_service_apts_var.get())
            ):
                self.service_tree.insert(
                    "",
                    "end",
                    tags=("odd" if idx % 2 else "even",),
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
            for idx, row in enumerate(self.service.get_status_breakdown()):
                self.status_tree.insert(
                    "",
                    "end",
                    tags=("odd" if idx % 2 else "even",),
                    values=(
                        row["status"],
                        row["count"],
                        f"{float(row['total_fee_value']):.2f}",
                    ),
                )
        except Exception as error:
            messagebox.showerror("Report Error", f"Could not load summary reports:\n{error}")
