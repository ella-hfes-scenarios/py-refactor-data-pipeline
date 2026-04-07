"""
Employee Data Processing Pipeline — Monolithic Script

This script reads employee CSV data, validates fields, transforms salaries,
enriches with department budget data from an API mock, computes analytics,
and writes the final output.

Everything is in one giant function with deeply nested conditionals and no
error handling. Good luck reading it.

YOUR TASK: Refactor this into a clean, staged pipeline.
See README.md for full instructions.
"""
import csv
import json
import os
import sys
from datetime import datetime, date


# ---- Mock API for department budgets (do not modify) ----
DEPARTMENT_BUDGETS = {
    "Engineering": {"budget": 2000000, "headcount_target": 25, "growth_rate": 0.15},
    "Marketing": {"budget": 800000, "headcount_target": 12, "growth_rate": 0.08},
    "Sales": {"budget": 600000, "headcount_target": 15, "growth_rate": 0.10},
    "HR": {"budget": 400000, "headcount_target": 8, "growth_rate": 0.05},
    "Finance": {"budget": 500000, "headcount_target": 10, "growth_rate": 0.07},
}


def get_department_budget(department):
    """Mock API call to fetch department budget data."""
    if department in DEPARTMENT_BUDGETS:
        return DEPARTMENT_BUDGETS[department]
    return None


def process_employee_data(input_file, output_file):
    """Process employee data from CSV — everything in one monolithic function."""
    results = []
    errors = []
    stats = {
        "total_records": 0,
        "valid_records": 0,
        "invalid_records": 0,
        "skipped_records": 0,
        "departments": {},
    }

    # Read CSV
    raw_rows = []
    with open(input_file, "r") as f:
        reader = csv.DictReader(f)
        for row in reader:
            raw_rows.append(row)

    stats["total_records"] = len(raw_rows)

    for row in raw_rows:
        record = {}

        # ---- Validation block (deeply nested) ----
        if row.get("id"):
            try:
                record["id"] = int(row["id"])
            except ValueError:
                errors.append({"id": row.get("id"), "error": "Invalid ID format"})
                stats["invalid_records"] += 1
                continue
        else:
            errors.append({"id": None, "error": "Missing ID"})
            stats["invalid_records"] += 1
            continue

        if row.get("name"):
            name_parts = row["name"].strip().split()
            if len(name_parts) >= 2:
                record["first_name"] = name_parts[0]
                record["last_name"] = " ".join(name_parts[1:])
                record["full_name"] = row["name"].strip()
            else:
                errors.append({"id": record["id"], "error": "Name must have first and last name"})
                stats["invalid_records"] += 1
                continue
        else:
            errors.append({"id": record["id"], "error": "Missing name"})
            stats["invalid_records"] += 1
            continue

        if row.get("email"):
            email = row["email"].strip()
            if "@" in email and "." in email.split("@")[1]:
                record["email"] = email.lower()
            else:
                errors.append({"id": record["id"], "error": "Invalid email format"})
                stats["invalid_records"] += 1
                continue
        else:
            # Email is optional but flag it
            record["email"] = None
            stats["skipped_records"] += 1

        if row.get("department"):
            dept = row["department"].strip()
            valid_departments = ["Engineering", "Marketing", "Sales", "HR", "Finance"]
            if dept in valid_departments:
                record["department"] = dept
            else:
                errors.append({"id": record["id"], "error": f"Unknown department: {dept}"})
                stats["invalid_records"] += 1
                continue
        else:
            errors.append({"id": record["id"], "error": "Missing department"})
            stats["invalid_records"] += 1
            continue

        if row.get("salary"):
            try:
                salary = float(row["salary"])
                if salary > 0:
                    record["salary"] = salary
                else:
                    errors.append({"id": record["id"], "error": "Salary must be positive"})
                    stats["invalid_records"] += 1
                    continue
            except ValueError:
                errors.append({"id": record["id"], "error": "Invalid salary format"})
                stats["invalid_records"] += 1
                continue
        else:
            # Salary missing — skip record
            errors.append({"id": record["id"], "error": "Missing salary"})
            stats["skipped_records"] += 1
            continue

        if row.get("start_date"):
            try:
                sd = datetime.strptime(row["start_date"].strip(), "%Y-%m-%d").date()
                record["start_date"] = sd
                today = date.today()
                delta = today - sd
                record["tenure_years"] = round(delta.days / 365.25, 1)
            except ValueError:
                errors.append({"id": record["id"], "error": "Invalid date format"})
                stats["invalid_records"] += 1
                continue
        else:
            errors.append({"id": record["id"], "error": "Missing start date"})
            stats["invalid_records"] += 1
            continue

        if row.get("performance_score"):
            try:
                score = float(row["performance_score"])
                if 0 <= score <= 5:
                    record["performance_score"] = score
                else:
                    errors.append({"id": record["id"], "error": "Performance score out of range"})
                    stats["invalid_records"] += 1
                    continue
            except ValueError:
                errors.append({"id": record["id"], "error": "Invalid performance score"})
                stats["invalid_records"] += 1
                continue
        else:
            record["performance_score"] = None

        if row.get("location"):
            record["location"] = row["location"].strip()
        else:
            record["location"] = "Unknown"

        # ---- Transformation block ----

        # Salary band classification
        salary = record["salary"]
        if salary < 60000:
            record["salary_band"] = "Junior"
        else:
            if salary < 80000:
                record["salary_band"] = "Mid"
            else:
                if salary < 100000:
                    record["salary_band"] = "Senior"
                else:
                    record["salary_band"] = "Staff"

        # Performance tier
        if record["performance_score"] is not None:
            ps = record["performance_score"]
            if ps >= 4.5:
                record["performance_tier"] = "Exceptional"
            else:
                if ps >= 3.5:
                    record["performance_tier"] = "Strong"
                else:
                    if ps >= 2.5:
                        record["performance_tier"] = "Adequate"
                    else:
                        record["performance_tier"] = "Needs Improvement"
        else:
            record["performance_tier"] = "Unrated"

        # Salary adjustment recommendation
        if record["performance_score"] is not None:
            if record["performance_tier"] == "Exceptional":
                if record["tenure_years"] >= 3:
                    record["recommended_raise_pct"] = 12.0
                else:
                    record["recommended_raise_pct"] = 8.0
            else:
                if record["performance_tier"] == "Strong":
                    if record["tenure_years"] >= 3:
                        record["recommended_raise_pct"] = 6.0
                    else:
                        record["recommended_raise_pct"] = 4.0
                else:
                    if record["performance_tier"] == "Adequate":
                        record["recommended_raise_pct"] = 2.0
                    else:
                        record["recommended_raise_pct"] = 0.0
        else:
            record["recommended_raise_pct"] = 0.0

        record["projected_salary"] = round(
            record["salary"] * (1 + record["recommended_raise_pct"] / 100), 2
        )

        # ---- Enrichment block (API mock) ----
        budget_data = get_department_budget(record["department"])
        if budget_data:
            record["dept_budget"] = budget_data["budget"]
            record["dept_headcount_target"] = budget_data["headcount_target"]
            record["dept_growth_rate"] = budget_data["growth_rate"]
        else:
            record["dept_budget"] = None
            record["dept_headcount_target"] = None
            record["dept_growth_rate"] = None

        # ---- Department stats aggregation ----
        dept = record["department"]
        if dept not in stats["departments"]:
            stats["departments"][dept] = {
                "count": 0,
                "total_salary": 0,
                "total_projected": 0,
                "scores": [],
                "salary_bands": {},
            }
        dept_stats = stats["departments"][dept]
        dept_stats["count"] += 1
        dept_stats["total_salary"] += record["salary"]
        dept_stats["total_projected"] += record["projected_salary"]
        if record["performance_score"] is not None:
            dept_stats["scores"].append(record["performance_score"])
        band = record["salary_band"]
        if band not in dept_stats["salary_bands"]:
            dept_stats["salary_bands"][band] = 0
        dept_stats["salary_bands"][band] += 1

        stats["valid_records"] += 1
        results.append(record)

    # ---- Compute final department analytics ----
    for dept, ds in stats["departments"].items():
        if ds["count"] > 0:
            ds["avg_salary"] = round(ds["total_salary"] / ds["count"], 2)
            ds["avg_projected"] = round(ds["total_projected"] / ds["count"], 2)
        else:
            ds["avg_salary"] = 0
            ds["avg_projected"] = 0
        if ds["scores"]:
            ds["avg_performance"] = round(sum(ds["scores"]) / len(ds["scores"]), 2)
        else:
            ds["avg_performance"] = None
        # Remove raw scores list from output
        del ds["scores"]

        # Budget utilization
        budget_info = get_department_budget(dept)
        if budget_info:
            ds["budget_utilization"] = round(ds["total_salary"] / budget_info["budget"] * 100, 1)
            ds["headcount_fill_rate"] = round(ds["count"] / budget_info["headcount_target"] * 100, 1)
        else:
            ds["budget_utilization"] = None
            ds["headcount_fill_rate"] = None

    # ---- Write output ----
    if results:
        fieldnames = [
            "id", "first_name", "last_name", "full_name", "email", "department",
            "salary", "salary_band", "start_date", "tenure_years",
            "performance_score", "performance_tier",
            "recommended_raise_pct", "projected_salary",
            "dept_budget", "dept_headcount_target", "dept_growth_rate",
            "location",
        ]
        with open(output_file, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for rec in results:
                writer.writerow(rec)

    return {
        "results": results,
        "errors": errors,
        "stats": stats,
    }


if __name__ == "__main__":
    input_path = sys.argv[1] if len(sys.argv) > 1 else "data/sample_input.csv"
    output_path = sys.argv[2] if len(sys.argv) > 2 else "data/output.csv"
    result = process_employee_data(input_path, output_path)
    print(f"Processed {result['stats']['total_records']} records")
    print(f"  Valid: {result['stats']['valid_records']}")
    print(f"  Invalid: {result['stats']['invalid_records']}")
    print(f"  Skipped: {result['stats']['skipped_records']}")
    print(f"  Errors: {len(result['errors'])}")
    print(f"\nDepartment stats:")
    for dept, ds in result["stats"]["departments"].items():
        print(f"  {dept}: {ds['count']} employees, avg salary ${ds['avg_salary']:,.2f}")
