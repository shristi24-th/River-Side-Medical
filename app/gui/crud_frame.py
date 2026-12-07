
import tkinter as tk
from tkinter import ttk, messagebox

from app.models.models import (
    User,
    Patient,
    Staff,
    Service,
    Appointment,
    Role,
    StaffRole,
    ServiceProvider
)

from app.utils.converters import convert_value


MODEL_MAP = {

    "User Admin": User,

    "Patients": Patient,

    "Staff": Staff,

    "Services": Service,

    "Appointments": Appointment,

    "Roles": Role,

    "Staff Roles": StaffRole,

    "Service Providers": ServiceProvider
}


class CRUDFrame(ttk.Frame):

    def __init__(self, parent, service, entity_name):

        super().__init__(parent, padding=10)

        self.service = service
        self.entity_name = entity_name

        self.model = MODEL_MAP[entity_name]

        self.column_names = [
            column.name
            for column in self.model.__table__.columns
        ]

        self.pk_columns = [
            column.name
            for column in self.model.__table__.primary_key.columns
        ]

        self.selected_key = None

        self._build_form()
        self._build_table()

        self.refresh()

    # ==================================
    # FORM
    # ==================================

    def _build_form(self):

        form = ttk.LabelFrame(
            self,
            text=f"{self.entity_name} Details",
            padding=10
        )

        form.pack(fill="x", pady=10)

        self.entries = {}

        for index, column in enumerate(
            self.model.__table__.columns
        ):

            row, col = divmod(index, 2)

            cell = ttk.Frame(form)

            cell.grid(
                row=row,
                column=col,
                padx=5,
                pady=5,
                sticky="ew"
            )

            ttk.Label(
                cell,
                text=column.name.replace("_", " ").title(),
                width=22
            ).pack(side="left")

            if column.type.__class__.__name__ == "Boolean":

                widget = ttk.Combobox(
                    cell,
                    values=["", "True", "False"],
                    state="readonly",
                    width=22
                )

            else:

                widget = ttk.Entry(
                    cell,
                    width=25
                )

            widget.pack(side="left", fill="x", expand=True)

            self.entries[column.name] = widget

        for col in range(2):
            form.columnconfigure(col, weight=1)

        # Buttons
        buttons = ttk.Frame(self)

        buttons.pack(fill="x", pady=5)

        ttk.Button(
            buttons,
            text="Create",
            command=self.create_record
        ).pack(side="left", padx=4)

        ttk.Button(
            buttons,
            text="Update",
            command=self.update_record
        ).pack(side="left", padx=4)

        ttk.Button(
            buttons,
            text="Delete",
            command=self.delete_record
        ).pack(side="left", padx=4)

        ttk.Button(
            buttons,
            text="Clear",
            command=self.clear_form
        ).pack(side="left", padx=4)

        ttk.Button(
            buttons,
            text="Refresh",
            command=self.refresh
        ).pack(side="left", padx=4)

    # ==================================
    # TABLE
    # ==================================

    def _build_table(self):

        table_frame = ttk.Frame(self)

        table_frame.pack(fill="both", expand=True)

        self.tree = ttk.Treeview(
            table_frame,
            columns=self.column_names,
            show="headings",
            height=14
        )

        for name in self.column_names:

            self.tree.heading(
                name,
                text=name.replace("_", " ").title()
            )

            self.tree.column(
                name,
                width=135,
                minwidth=90
            )

        y_scroll = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.tree.yview
        )

        x_scroll = ttk.Scrollbar(
            table_frame,
            orient="horizontal",
            command=self.tree.xview
        )

        self.tree.configure(
            yscrollcommand=y_scroll.set,
            xscrollcommand=x_scroll.set
        )

        self.tree.grid(row=0, column=0, sticky="nsew")

        y_scroll.grid(row=0, column=1, sticky="ns")

        x_scroll.grid(row=1, column=0, sticky="ew")

        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        self.tree.bind(
            "<<TreeviewSelect>>",
            self.on_select
        )

    # ==================================
    # GET FORM DATA
    # ==================================

    def _get_form_data(self):

        data = {}

        for name, widget in self.entries.items():

            raw = widget.get().strip()

            column = self.model.__table__.columns[name]

            # Let SQLAlchemy supply automatic defaults
            if raw == "" and (
                column.server_default is not None
                or column.default is not None
            ):
                continue

            value = convert_value(column, raw)

            if value is not None or column.nullable:
                data[name] = value

        return data

    # ==================================
    # CREATE
    # ==================================

    def create_record(self):

        try:

            data = self._get_form_data()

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

        except Exception as e:

            messagebox.showerror(
                "Create Failed",
                str(e)
            )

    # ==================================
    # UPDATE
    # ==================================

    def update_record(self):

        if self.selected_key is None:

            messagebox.showwarning(
                "Warning",
                "Please select a record first."
            )

            return

        if len(self.pk_columns) > 1:

            messagebox.showinfo(
                "Information",
                "Bridge records cannot be updated. "
                "Delete and create again."
            )

            return

        try:

            data = self._get_form_data()

            result = self.service.update(
                self.entity_name,
                self.selected_key,
                data
            )

            if not result:

                messagebox.showwarning(
                    "Not Found",
                    "Record does not exist."
                )

                return

            messagebox.showinfo(
                "Success",
                "Record updated successfully."
            )

            self.clear_form()
            self.refresh()

        except Exception as e:

            messagebox.showerror(
                "Update Failed",
                str(e)
            )

    # ==================================
    # DELETE
    # ==================================

    def delete_record(self):

        if self.selected_key is None:

            messagebox.showwarning(
                "Warning",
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

            if result:

                messagebox.showinfo(
                    "Success",
                    "Record deleted successfully."
                )

            else:

                messagebox.showwarning(
                    "Not Found",
                    "Record does not exist."
                )

            self.clear_form()
            self.refresh()

        except Exception as e:

            messagebox.showerror(
                "Delete Failed",
                str(e)
            )

    # ==================================
    # READ ALL
    # ==================================

    def refresh(self):

        for item in self.tree.get_children():

            self.tree.delete(item)

        try:

            records = self.service.get_all(
                self.entity_name
            )

            for record in records:

                values = []

                for name in self.column_names:

                    value = getattr(record, name, None)

                    values.append(
                        "" if value is None else str(value)
                    )

                self.tree.insert(
                    "",
                    "end",
                    values=values
                )

        except Exception as e:

            messagebox.showerror(
                "Read Failed",
                str(e)
            )

    # ==================================
    # SELECT RECORD
    # ==================================

    def on_select(self, event=None):

        selected = self.tree.selection()

        if not selected:
            return

        values = self.tree.item(
            selected[0],
            "values"
        )

        key_values = [
            values[self.column_names.index(key)]
            for key in self.pk_columns
        ]

        if len(self.pk_columns) == 1:

            self.selected_key = key_values[0]

        else:

            self.selected_key = dict(
                zip(self.pk_columns, key_values)
            )

        for name, widget in self.entries.items():

            value = values[
                self.column_names.index(name)
            ]

            if isinstance(widget, ttk.Combobox):

                widget.set(value)

            else:

                widget.delete(0, tk.END)
                widget.insert(0, value)

    # ==================================
    # CLEAR FORM
    # ==================================

    def clear_form(self):

        self.selected_key = None

        for widget in self.entries.values():

            if isinstance(widget, ttk.Combobox):

                widget.set("")

            else:

                widget.delete(0, tk.END)

        for item in self.tree.selection():

            self.tree.selection_remove(item)
