"""One-off script to generate sample Excel files for testing the merge agent.

Creates two pairs of files in sample_data/:
  - Employee_Master.xlsx / Employee_Salary.xlsx: exact column-name match ("Employee ID")
  - Staff_Directory.xlsx / Payroll_Data.xlsx: semantic-only match ("Emp_ID" vs "Staff Code"
    have different names, but "Full Name" / "Employee" overlap in values)
"""

import os

import pandas as pd

OUT_DIR = os.path.join(os.path.dirname(__file__), "sample_data")
os.makedirs(OUT_DIR, exist_ok=True)

# --- Pair 1: exact column-name match -------------------------------------------------
employee_master = pd.DataFrame(
    {
        "Employee ID": ["E001", "E002", "E003", "E004", "E005"],
        "Name": ["Alice Johnson", "Bob Smith", "Carla Diaz", "David Lee", "Eve Turner"],
        "Department": ["Engineering", "Sales", "Engineering", "Marketing", "HR"],
        "Location": ["Bengaluru", "Mumbai", "Bengaluru", "Delhi", "Pune"],
    }
)

employee_salary = pd.DataFrame(
    {
        "Employee ID": ["E001", "E002", "E003", "E004", "E006"],
        "Monthly Salary": [95000, 78000, 88000, 72000, 65000],
        "Currency": ["INR", "INR", "INR", "INR", "INR"],
    }
)

employee_master.to_excel(os.path.join(OUT_DIR, "Employee_Master.xlsx"), index=False)
employee_salary.to_excel(os.path.join(OUT_DIR, "Employee_Salary.xlsx"), index=False)

# --- Pair 2: semantic-only match (different column names, no shared name) ------------
staff_directory = pd.DataFrame(
    {
        "Emp_ID": ["E001", "E002", "E003", "E004", "E005"],
        "Full Name": ["Alice Johnson", "Bob Smith", "Carla Diaz", "David Lee", "Eve Turner"],
        "Role": ["Software Engineer", "Account Executive", "Senior Engineer", "Marketing Lead", "HR Manager"],
    }
)

payroll_data = pd.DataFrame(
    {
        "Staff Code": ["E001", "E002", "E003", "E004", "E005"],
        "Annual Bonus": [120000, 90000, 110000, 85000, 70000],
        "Tax Regime": ["New", "Old", "New", "New", "Old"],
    }
)

staff_directory.to_excel(os.path.join(OUT_DIR, "Staff_Directory.xlsx"), index=False)
payroll_data.to_excel(os.path.join(OUT_DIR, "Payroll_Data.xlsx"), index=False)

print("Sample files written to", OUT_DIR)
print(os.listdir(OUT_DIR))
