"""
Employee Payroll Management System
-----------------------------------
A GUI-based payroll system demonstrating core OOP principles:
- Abstraction (ABC, abstract methods)
- Inheritance (Manager, Developer, Intern from Employee)
- Polymorphism (each subclass calculates pay differently)
- Encapsulation (private attributes with property getters/setters)

Run this from Jupyter (Anaconda) with:
    %run payroll_system.py
or directly from terminal:
    python payroll_system.py
"""

import json
import os
from abc import ABC, abstractmethod
import tkinter as tk
from tkinter import ttk, messagebox


# ---------------------------------------------------------------------------
# DOMAIN MODEL (OOP CORE)
# ---------------------------------------------------------------------------

class Employee(ABC):
    """Abstract base class for all employee types."""

    _id_counter = 1

    def __init__(self, name: str, base_salary: float):
        self._id = Employee._id_counter
        Employee._id_counter += 1
        self._name = name
        self._base_salary = base_salary

    # --- Encapsulation: controlled access via properties ---
    @property
    def id(self):
        return self._id

    @property
    def name(self):
        return self._name

    @property
    def base_salary(self):
        return self._base_salary

    @base_salary.setter
    def base_salary(self, value):
        if value < 0:
            raise ValueError("Base salary cannot be negative.")
        self._base_salary = value

    @abstractmethod
    def calculate_pay(self) -> float:
        """Each subclass must define its own pay calculation."""
        pass

    @abstractmethod
    def role_label(self) -> str:
        """Short string identifying the employee type, for GUI/JSON."""
        pass

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "role": self.role_label(),
            "base_salary": self.base_salary,
        }

    def __str__(self):
        return f"[{self.role_label()}] {self.name} - Pay: ${self.calculate_pay():,.2f}"


class Manager(Employee):
    def __init__(self, name: str, base_salary: float, bonus: float = 0.0):
        super().__init__(name, base_salary)
        self.bonus = bonus

    def calculate_pay(self) -> float:
        return self.base_salary + self.bonus

    def role_label(self) -> str:
        return "Manager"

    def to_dict(self):
        d = super().to_dict()
        d["bonus"] = self.bonus
        return d


class Developer(Employee):
    def __init__(self, name: str, base_salary: float,
                 overtime_hours: float = 0.0, overtime_rate: float = 25.0):
        super().__init__(name, base_salary)
        self.overtime_hours = overtime_hours
        self.overtime_rate = overtime_rate

    def calculate_pay(self) -> float:
        return self.base_salary + (self.overtime_hours * self.overtime_rate)

    def role_label(self) -> str:
        return "Developer"

    def to_dict(self):
        d = super().to_dict()
        d["overtime_hours"] = self.overtime_hours
        d["overtime_rate"] = self.overtime_rate
        return d


class Intern(Employee):
    def __init__(self, name: str, stipend: float = 500.0):
        super().__init__(name, base_salary=stipend)

    def calculate_pay(self) -> float:
        return self.base_salary  # interns just get a flat stipend

    def role_label(self) -> str:
        return "Intern"


class PayrollSystem:
    """Manages a collection of Employee objects (composition)."""

    def __init__(self):
        self._employees = []  # list of Employee

    def add_employee(self, employee: Employee):
        self._employees.append(employee)

    def remove_employee(self, employee_id: int) -> bool:
        for emp in self._employees:
            if emp.id == employee_id:
                self._employees.remove(emp)
                return True
        return False

    def get_all(self):
        return list(self._employees)

    def total_payroll(self) -> float:
        return sum(emp.calculate_pay() for emp in self._employees)

    def save_to_json(self, filepath: str):
        data = [emp.to_dict() for emp in self._employees]
        with open(filepath, "w") as f:
            json.dump(data, f, indent=2)

    def load_from_json(self, filepath: str):
        if not os.path.exists(filepath):
            return
        with open(filepath, "r") as f:
            data = json.load(f)
        self._employees.clear()
        for item in data:
            role = item.get("role")
            if role == "Manager":
                emp = Manager(item["name"], item["base_salary"], item.get("bonus", 0))
            elif role == "Developer":
                emp = Developer(item["name"], item["base_salary"],
                                 item.get("overtime_hours", 0), item.get("overtime_rate", 25))
            elif role == "Intern":
                emp = Intern(item["name"], item["base_salary"])
            else:
                continue
            emp._id = item["id"]
            self._employees.append(emp)
        if self._employees:
            Employee._id_counter = max(e.id for e in self._employees) + 1


# ---------------------------------------------------------------------------
# GUI LAYER (Tkinter)
# ---------------------------------------------------------------------------

class PayrollApp:
    SAVE_FILE = "payroll_data.json"

    def __init__(self, root):
        self.root = root
        self.root.title("Employee Payroll Management System")
        self.root.geometry("760x520")
        self.root.resizable(False, False)

        self.system = PayrollSystem()
        self.system.load_from_json(self.SAVE_FILE)

        self._build_form()
        self._build_table()
        self._build_footer()
        self._refresh_table()

    # ---- UI construction ----
    def _build_form(self):
        frame = ttk.LabelFrame(self.root, text="Add Employee")
        frame.pack(fill="x", padx=10, pady=10)

        ttk.Label(frame, text="Name:").grid(row=0, column=0, padx=5, pady=5, sticky="e")
        self.name_var = tk.StringVar()
        ttk.Entry(frame, textvariable=self.name_var, width=20).grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(frame, text="Role:").grid(row=0, column=2, padx=5, pady=5, sticky="e")
        self.role_var = tk.StringVar(value="Developer")
        role_combo = ttk.Combobox(frame, textvariable=self.role_var,
                                   values=["Manager", "Developer", "Intern"],
                                   state="readonly", width=12)
        role_combo.grid(row=0, column=3, padx=5, pady=5)
        role_combo.bind("<<ComboboxSelected>>", lambda e: self._update_dynamic_fields())

        ttk.Label(frame, text="Base Salary / Stipend:").grid(row=1, column=0, padx=5, pady=5, sticky="e")
        self.salary_var = tk.StringVar()
        ttk.Entry(frame, textvariable=self.salary_var, width=20).grid(row=1, column=1, padx=5, pady=5)

        # Dynamic extra field (bonus for Manager / overtime for Developer)
        self.extra_label = ttk.Label(frame, text="Bonus:")
        self.extra_label.grid(row=1, column=2, padx=5, pady=5, sticky="e")
        self.extra_var = tk.StringVar()
        self.extra_entry = ttk.Entry(frame, textvariable=self.extra_var, width=12)
        self.extra_entry.grid(row=1, column=3, padx=5, pady=5)

        ttk.Button(frame, text="Add Employee", command=self._add_employee).grid(
            row=0, column=4, rowspan=2, padx=15, pady=5, sticky="ns")

    def _update_dynamic_fields(self):
        role = self.role_var.get()
        if role == "Manager":
            self.extra_label.config(text="Bonus:")
            self.extra_entry.config(state="normal")
        elif role == "Developer":
            self.extra_label.config(text="Overtime Hrs:")
            self.extra_entry.config(state="normal")
        else:  # Intern
            self.extra_label.config(text="(n/a)")
            self.extra_var.set("")
            self.extra_entry.config(state="disabled")

    def _build_table(self):
        columns = ("id", "name", "role", "salary", "pay")
        self.tree = ttk.Treeview(self.root, columns=columns, show="headings", height=14)
        headings = {"id": "ID", "name": "Name", "role": "Role",
                    "salary": "Base Salary", "pay": "Calculated Pay"}
        widths = {"id": 40, "name": 180, "role": 100, "salary": 130, "pay": 150}
        for col in columns:
            self.tree.heading(col, text=headings[col])
            self.tree.column(col, width=widths[col], anchor="center")
        self.tree.pack(fill="both", expand=True, padx=10, pady=5)

    def _build_footer(self):
        frame = ttk.Frame(self.root)
        frame.pack(fill="x", padx=10, pady=10)

        ttk.Button(frame, text="Delete Selected", command=self._delete_employee).pack(side="left", padx=5)
        ttk.Button(frame, text="Save", command=self._save).pack(side="left", padx=5)
        ttk.Button(frame, text="Reload", command=self._reload).pack(side="left", padx=5)

        self.total_label = ttk.Label(frame, text="Total Payroll: $0.00",
                                      font=("Segoe UI", 11, "bold"))
        self.total_label.pack(side="right", padx=10)

    # ---- Actions ----
    def _add_employee(self):
        name = self.name_var.get().strip()
        role = self.role_var.get()
        try:
            salary = float(self.salary_var.get())
        except ValueError:
            messagebox.showerror("Invalid Input", "Salary/stipend must be a number.")
            return
        if not name:
            messagebox.showerror("Invalid Input", "Name cannot be empty.")
            return

        try:
            if role == "Manager":
                bonus = float(self.extra_var.get() or 0)
                emp = Manager(name, salary, bonus)
            elif role == "Developer":
                hours = float(self.extra_var.get() or 0)
                emp = Developer(name, salary, hours)
            else:
                emp = Intern(name, salary)
        except ValueError:
            messagebox.showerror("Invalid Input", "Extra field must be a number.")
            return

        self.system.add_employee(emp)
        self.name_var.set("")
        self.salary_var.set("")
        self.extra_var.set("")
        self._refresh_table()

    def _delete_employee(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Select Employee", "Select an employee to delete first.")
            return
        emp_id = int(self.tree.item(selected[0])["values"][0])
        self.system.remove_employee(emp_id)
        self._refresh_table()

    def _save(self):
        self.system.save_to_json(self.SAVE_FILE)
        messagebox.showinfo("Saved", f"Payroll data saved to {self.SAVE_FILE}")

    def _reload(self):
        self.system.load_from_json(self.SAVE_FILE)
        self._refresh_table()

    def _refresh_table(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for emp in self.system.get_all():
            self.tree.insert("", "end", values=(
                emp.id, emp.name, emp.role_label(),
                f"${emp.base_salary:,.2f}", f"${emp.calculate_pay():,.2f}"
            ))
        self.total_label.config(text=f"Total Payroll: ${self.system.total_payroll():,.2f}")


# ---------------------------------------------------------------------------
# ENTRY POINT
# ---------------------------------------------------------------------------

def main():
    root = tk.Tk()
    app = PayrollApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
