import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date, datetime

from tkcalendar import Calendar
from sqlalchemy import Date, DateTime, Boolean, Float, Integer

from app.models.models import (
    User,
    Patient,
    Staff,
    Service,
    Appointment,
    Role,
    StaffRole,
    ServiceProvider,
)


class DatePicker(ttk.Frame):

    def __init__(self, master=None, width=26, allow_empty=False):
        super().__init__(master)

        self.allow_empty = allow_empty
        self._date = None if allow_empty else date.today()
        self._popup = None
        self._calendar = None

        self._var = tk.StringVar(
            value="" if self._date is None else self._date.isoformat()
        )

        self._entry = ttk.Entry(
            self,
            textvariable=self._var,
            width=width,
            state="readonly"
        )
        self._entry.pack(side="left", fill="x", expand=True)

        self._button = ttk.Button(
            self,
            text="📅",
            width=3,
            command=self.open_calendar
        )
        self._button.pack(side="left", padx=(4, 0))

        # Clicking the field itself also opens the calendar.
        self._entry.bind("<Button-1>", self._on_entry_click)

    def _on_entry_click(self, event):
        self.open_calendar()
        return "break"  # don't let the entry grab focus from the popup

    # ---- value access -------------------------------------------------

    def get(self):
        return self._var.get()

    def get_date(self):
        return self._date

    def set_date(self, value):
        if value is None or value == "":
            # Optional pickers go blank; required pickers fall back to today
            # so a stale value from a previous record never lingers.
            if self.allow_empty:
                self._date = None
                self._var.set("")
            else:
                self._date = date.today()
                self._var.set(self._date.isoformat())
            return

        if isinstance(value, datetime):
            value = value.date()
        elif isinstance(value, str):
            value = datetime.fromisoformat(value).date()

        self._date = value
        self._var.set(value.isoformat())

    def reset(self):
        """Back to the initial value: blank if optional, else today."""
        self.set_date(None)

    # ---- calendar window ----------------------------------------------

    def open_calendar(self):
        # Already open: just bring it to the front.
        if self._popup is not None and self._popup.winfo_exists():
            self._popup.lift()
            self._popup.focus_force()
            return

        popup = tk.Toplevel(self)
        popup.title("Select Date")
        popup.resizable(False, False)
        popup.transient(self.winfo_toplevel())

        initial = self._date or date.today()

        self._calendar = Calendar(
            popup,
            selectmode="day",
            date_pattern="yyyy-mm-dd",
            year=initial.year,
            month=initial.month,
            day=initial.day
        )
        self._calendar.pack(padx=8, pady=8)

        buttons = ttk.Frame(popup)
        buttons.pack(fill="x", padx=8, pady=(0, 8))

        ttk.Button(
            buttons,
            text="Today",
            command=lambda: self._choose(date.today())
        ).pack(side="left")

        if self.allow_empty:
            ttk.Button(
                buttons,
                text="Clear",
                command=self._clear_and_close
            ).pack(side="left", padx=(4, 0))

        ttk.Button(
            buttons,
            text="Cancel",
            command=self.close_calendar
        ).pack(side="right")

        self._calendar.bind("<<CalendarSelected>>", self._on_calendar_selected)
        popup.protocol("WM_DELETE_WINDOW", self.close_calendar)
        popup.bind("<Escape>", lambda event: self.close_calendar())

        # Place the window just below the field, kept on screen.
        self.update_idletasks()
        popup.update_idletasks()
        width = popup.winfo_reqwidth()
        height = popup.winfo_reqheight()
        x = self.winfo_rootx()
        y = self.winfo_rooty() + self.winfo_height()

        screen_w = popup.winfo_screenwidth()
        screen_h = popup.winfo_screenheight()
        if x + width > screen_w:
            x = max(0, screen_w - width - 10)
        if y + height > screen_h - 60:
            y = max(0, self.winfo_rooty() - height - 30)
        popup.geometry(f"+{x}+{y}")

        self._popup = popup
        popup.after_idle(self._grab_popup)

    def _grab_popup(self, attempts=10):
        popup = self._popup
        if popup is None or not popup.winfo_exists():
            return
        try:
            popup.grab_set()
            popup.focus_force()
        except tk.TclError:
            # Window not visible yet; try again shortly.
            if attempts > 0:
                popup.after(50, lambda: self._grab_popup(attempts - 1))

    def _on_calendar_selected(self, event):
        calendar = self._calendar
        if calendar is None:
            return
        try:
            chosen = calendar.selection_get()
        except Exception:
            chosen = None
        # Ignore events with no actual selection (e.g. month navigation).
        if chosen is not None:
            self._choose(chosen)

    def _choose(self, value):
        if value is None:
            return
        self.set_date(value)
        self._close_later()

    def _clear_and_close(self):
        self.set_date(None)
        self._close_later()

    def _close_later(self):
        # Never destroy the calendar from inside its own event handler.
        self.after(10, self.close_calendar)

    def close_calendar(self):
        popup = self._popup
        self._popup = None
        self._calendar = None

        if popup is not None and popup.winfo_exists():
            try:
                popup.grab_release()
            except tk.TclError:
                pass
            popup.destroy()


MODEL_MAP = {
    "User Admin": User,
    "Patients": Patient,
    "Staff": Staff,
    "Services": Service,
    "Appointments": Appointment,
    "Roles": Role,
    "Staff Roles": StaffRole,
    "Service Providers": ServiceProvider,
}

BRIDGE_KEYS = {
    "Staff Roles": ["staff_id", "role_id"],
    "Service Providers": ["service_id", "staff_id"],
}


class CRUDFrame(ttk.Frame):

    def __init__(self, parent, service, entity_name):
        super().__init__(parent, padding=10)

        self.service = service
        self.entity_name = entity_name
        self.model = MODEL_MAP[entity_name]

        self.is_bridge = entity_name in BRIDGE_KEYS
        self.key_fields = BRIDGE_KEYS.get(entity_name, [])

        self.columns = list(self.model.__table__.columns)
        self.primary_keys = [
            column.name
            for column in self.model.__table__.primary_key.columns
        ]

        self.entries = {}
        self.field_columns = {}
        self.dropdown_maps = {}
        self.row_keys = {}

        self.selected_key = None

        self.build_form()
        self.build_buttons()
        self.build_table()
        self.refresh()

    # -------------------------------------------------
    # FIELD LABELS
    # -------------------------------------------------

    def field_label(self, field):
        return field.replace("_", " ").title()

    def is_required(self, column):
        has_default = (
            column.default is not None
            or column.server_default is not None
        )

        return not column.nullable and not has_default

    # -------------------------------------------------
    # BUILD FORM
    # -------------------------------------------------

    def build_form(self):

        form = ttk.LabelFrame(
            self,
            text=f"{self.entity_name} Information",
            padding=10
        )
        form.pack(fill="x", pady=5)

        if self.is_bridge:
            fields = self.key_fields
        else:
            fields = [column.name for column in self.columns]

        for index, field in enumerate(fields):

            column = self.model.__table__.columns[field]

            label_text = self.field_label(field)

            if self.is_required(column):
                label_text += " *"

            row = index // 2
            col = (index % 2) * 2

            ttk.Label(
                form,
                text=label_text
            ).grid(
                row=row,
                column=col,
                sticky="w",
                padx=5,
                pady=6
            )

            widget = self.create_field_widget(
                form,
                field,
                column
            )

            widget.grid(
                row=row,
                column=col + 1,
                sticky="ew",
                padx=5,
                pady=6
            )

            form.columnconfigure(col + 1, weight=1)

            self.entries[field] = widget
            self.field_columns[field] = column

    # -------------------------------------------------
    # CREATE INPUT WIDGETS
    # -------------------------------------------------

    def create_field_widget(self, parent, field, column):

        # Dropdowns for bridge tables and appointments
        if self.is_bridge or (
            self.entity_name == "Appointments"
            and field in ["patient_id", "staff_id", "service_id"]
        ):

            options = self.get_dropdown_options(field)

            combo = ttk.Combobox(
                parent,
                values=list(options.keys()),
                state="readonly",
                width=28
            )

            self.dropdown_maps[field] = options

            return combo

        col_type = column.type

        # Boolean dropdown
        if isinstance(col_type, Boolean):

            combo = ttk.Combobox(
                parent,
                values=["True", "False"],
                state="readonly",
                width=28
            )

            return combo

        # Optional calendar picker for the next appointment date.
        # Must come BEFORE the generic Date check below.
        if (
            self.entity_name == "Appointments"
            and field == "next_appointment_date"
        ):
            return DatePicker(parent, width=26, allow_empty=True)

        # Date calendar picker (blank allowed only if the column is nullable)
        if isinstance(col_type, Date):
            return DatePicker(
                parent,
                width=26,
                allow_empty=column.nullable
            )

        # Normal text input
        return ttk.Entry(parent, width=30)

    # -------------------------------------------------
    # DROPDOWN OPTIONS
    # -------------------------------------------------

    def get_dropdown_options(self, field):

        options = {}

        # STAFF DROPDOWN
        if field == "staff_id":

            staff_records = self.service.get_all("Staff")

            for staff in staff_records:

                full_name = " ".join(
                    filter(
                        None,
                        [
                            staff.first_name,
                            staff.middle_name,
                            staff.last_name
                        ]
                    )
                )

                label = f"{full_name} ({staff.staff_id})"
                options[label] = staff.staff_id

        # ROLE DROPDOWN
        elif field == "role_id":

            roles = self.service.get_all("Roles")

            for role in roles:

                label = f"{role.role_name} ({role.role_id})"
                options[label] = role.role_id

        # SERVICE DROPDOWN
        elif field == "service_id":

            services = self.service.get_all("Services")

            for service in services:

                label = f"{service.name} ({service.service_id})"
                options[label] = service.service_id

        # PATIENT DROPDOWN
        elif field == "patient_id":

            patients = self.service.get_all("Patients")

            for patient in patients:

                full_name = " ".join(
                    filter(
                        None,
                        [
                            patient.first_name,
                            patient.middle_name,
                            patient.last_name
                        ]
                    )
                )

                label = f"{full_name} ({patient.patient_id})"
                options[label] = patient.patient_id

        return options

    # -------------------------------------------------
    # BUTTONS
    # -------------------------------------------------

    def build_buttons(self):

        button_frame = ttk.Frame(self)
        button_frame.pack(fill="x", pady=8)

        ttk.Button(
            button_frame,
            text="Create",
            command=self.create_record
        ).pack(side="left", padx=4)

        ttk.Button(
            button_frame,
            text="Update",
            command=self.update_record
        ).pack(side="left", padx=4)

        ttk.Button(
            button_frame,
            text="Delete",
            command=self.delete_record
        ).pack(side="left", padx=4)

        ttk.Button(
            button_frame,
            text="Clear",
            command=self.clear_form
        ).pack(side="left", padx=4)

        ttk.Button(
            button_frame,
            text="Refresh",
            command=self.refresh
        ).pack(side="left", padx=4)

    # -------------------------------------------------
    # TABLE
    # -------------------------------------------------

    def build_table(self):

        table_frame = ttk.Frame(self)
        table_frame.pack(fill="both", expand=True, pady=8)

        if self.is_bridge:
            display_columns = self.key_fields
        else:
            display_columns = [column.name for column in self.columns]

        self.tree = ttk.Treeview(
            table_frame,
            columns=display_columns,
            show="headings",
            height=15
        )

        for field in display_columns:

            heading = self.field_label(field)

            if self.is_bridge:
                if field == "staff_id":
                    heading = "Staff Name"
                elif field == "role_id":
                    heading = "Role Name"
                elif field == "service_id":
                    heading = "Service Name"

            self.tree.heading(field, text=heading)
            self.tree.column(field, width=160, anchor="center")

        scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.tree.yview
        )

        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(
            side="left",
            fill="both",
            expand=True
        )

        scrollbar.pack(side="right", fill="y")

        self.tree.bind(
            "<<TreeviewSelect>>",
            self.on_select
        )

    # -------------------------------------------------
    # CONVERT FORM DATA
    # -------------------------------------------------

    def get_form_data(self):

        data = {}

        for field, widget in self.entries.items():

            column = self.field_columns[field]

            if self.is_bridge:
                selected_label = widget.get()

                if not selected_label:
                    raise ValueError(
                        f"{self.field_label(field)} is required."
                    )

                data[field] = self.dropdown_maps[field][selected_label]
                continue

            raw_value = widget.get().strip()

            if raw_value == "":
                if self.is_required(column):
                    raise ValueError(
                        f"{self.field_label(field)} is required."
                    )

                # Let database defaults work.
                if (
                    column.default is not None
                    or column.server_default is not None
                ):
                    continue

                data[field] = None
                continue

            col_type = column.type

            if isinstance(col_type, Boolean):
                data[field] = raw_value == "True"

            elif isinstance(col_type, DateTime):
                data[field] = datetime.fromisoformat(raw_value)

            elif isinstance(col_type, Date):
                try:
                    data[field] = date.fromisoformat(raw_value)
                except ValueError:
                    raise ValueError(
                        f"Please select a valid date for "
                        f"{self.field_label(field)}."
                    )

            elif isinstance(col_type, Float):
                data[field] = float(raw_value)

            elif isinstance(col_type, Integer):
                data[field] = int(raw_value)

            else:
                data[field] = raw_value

        return data

    # -------------------------------------------------
    # CREATE
    # -------------------------------------------------

    def create_record(self):

        try:
            data = self.get_form_data()

            self.service.create(
                self.entity_name,
                data
            )

            messagebox.showinfo(
                "Success",
                "Record created successfully."
            )

            self.clear_form()
            self.refresh()

        except Exception as error:
            messagebox.showerror(
                "Error",
                str(error)
            )

    # -------------------------------------------------
    # UPDATE
    # -------------------------------------------------

    def update_record(self):

        if self.selected_key is None:
            messagebox.showwarning(
                "Select Record",
                "Please select a record first."
            )
            return

        if self.is_bridge:
            messagebox.showinfo(
                "Not Available",
                "Bridge records cannot be updated. "
                "Delete the existing record and create it again."
            )
            return

        try:
            data = self.get_form_data()

            record_id = self.selected_key

            result = self.service.update(
                self.entity_name,
                record_id,
                data
            )

            if result is False:
                messagebox.showwarning(
                    "Not Found",
                    "Record was not found."
                )
                return

            messagebox.showinfo(
                "Success",
                "Record updated successfully."
            )

            self.clear_form()
            self.refresh()

        except Exception as error:
            messagebox.showerror(
                "Error",
                str(error)
            )

    # -------------------------------------------------
    # DELETE
    # -------------------------------------------------

    def delete_record(self):

        if self.selected_key is None:
            messagebox.showwarning(
                "Select Record",
                "Please select a record first."
            )
            return

        confirm = messagebox.askyesno(
            "Confirm Delete",
            "Are you sure you want to delete this record?"
        )

        if not confirm:
            return

        try:
            result = self.service.delete(
                self.entity_name,
                self.selected_key
            )

            if result is False:
                messagebox.showwarning(
                    "Not Found",
                    "Record was not found."
                )
                return

            messagebox.showinfo(
                "Success",
                "Record deleted successfully."
            )

            self.clear_form()
            self.refresh()

        except Exception as error:
            messagebox.showerror(
                "Error",
                str(error)
            )

    # -------------------------------------------------
    # REFRESH TABLE
    # -------------------------------------------------

    def refresh(self):

        for item in self.tree.get_children():
            self.tree.delete(item)

        self.row_keys.clear()

        try:
            records = self.service.get_all(self.entity_name)

            for index, record in enumerate(records):

                if self.is_bridge:

                    if self.entity_name == "Staff Roles":
                        staff = self.service.get_by_id(
                            "Staff",
                            record.staff_id
                        )
                        role = self.service.get_by_id(
                            "Roles",
                            record.role_id
                        )

                        staff_name = self.full_name(staff)
                        role_name = role.role_name if role else "Unknown"

                        values = (staff_name, role_name)

                        key = {
                            "staff_id": record.staff_id,
                            "role_id": record.role_id
                        }

                    else:
                        service = self.service.get_by_id(
                            "Services",
                            record.service_id
                        )
                        staff = self.service.get_by_id(
                            "Staff",
                            record.staff_id
                        )

                        service_name = (
                            service.name if service else "Unknown"
                        )
                        staff_name = self.full_name(staff)

                        values = (service_name, staff_name)

                        key = {
                            "service_id": record.service_id,
                            "staff_id": record.staff_id
                        }

                else:
                    values = tuple(
                        getattr(record, column.name)
                        for column in self.columns
                    )

                    key = getattr(
                        record,
                        self.primary_keys[0]
                    )

                item_id = str(index)

                self.tree.insert(
                    "",
                    "end",
                    iid=item_id,
                    values=values
                )

                self.row_keys[item_id] = key

        except Exception as error:
            messagebox.showerror(
                "Error",
                f"Could not load records:\n{error}"
            )

    # -------------------------------------------------
    # FULL NAME
    # -------------------------------------------------

    def full_name(self, staff):

        if staff is None:
            return "Unknown"

        return " ".join(
            filter(
                None,
                [
                    staff.first_name,
                    staff.middle_name,
                    staff.last_name
                ]
            )
        )

    # -------------------------------------------------
    # SELECT TABLE ROW
    # -------------------------------------------------

    def on_select(self, event):

        selection = self.tree.selection()

        if not selection:
            return

        item_id = selection[0]
        self.selected_key = self.row_keys[item_id]

        if self.is_bridge:

            for field in self.key_fields:

                widget = self.entries[field]
                selected_id = self.selected_key[field]

                for label, record_id in self.dropdown_maps[field].items():
                    if record_id == selected_id:
                        widget.set(label)
                        break

            return

        record = self.service.get_by_id(
            self.entity_name,
            self.selected_key
        )

        if record is None:
            return

        for field, widget in self.entries.items():

            value = getattr(record, field)

            if isinstance(widget, DatePicker):
                # Blank values clear optional pickers, reset required ones.
                widget.set_date(value)

            elif isinstance(widget, ttk.Combobox):
                if isinstance(self.field_columns[field].type, Boolean):
                    widget.set(
                        "" if value is None else str(bool(value))
                    )
                else:
                    widget.set("" if value is None else str(value))

            else:
                widget.delete(0, "end")

                if value is not None:
                    widget.insert(0, str(value))

    # -------------------------------------------------
    # CLEAR FORM
    # -------------------------------------------------

    def clear_form(self):

        self.selected_key = None

        for widget in self.entries.values():

            if isinstance(widget, DatePicker):
                widget.reset()

            elif isinstance(widget, ttk.Combobox):
                widget.set("")

            else:
                widget.delete(0, "end")

        for item in self.tree.selection():
            self.tree.selection_remove(item)
