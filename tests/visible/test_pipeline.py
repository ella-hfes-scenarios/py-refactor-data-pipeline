"""Visible tests — verify pipeline output correctness."""
import os
import csv
import pytest
from pipeline import process_employee_data


class TestBasicProcessing:
    def test_processes_sample_data(self, sample_input_path, output_path):
        result = process_employee_data(sample_input_path, output_path)
        assert result["stats"]["total_records"] == 20
        assert result["stats"]["valid_records"] > 0

    def test_output_file_created(self, sample_input_path, output_path):
        process_employee_data(sample_input_path, output_path)
        assert os.path.exists(output_path)

    def test_output_has_correct_columns(self, sample_input_path, output_path):
        process_employee_data(sample_input_path, output_path)
        with open(output_path) as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames
        expected = [
            "id", "first_name", "last_name", "full_name", "email",
            "department", "salary", "salary_band",
        ]
        for col in expected:
            assert col in fieldnames, f"Missing column: {col}"

    def test_minimal_csv(self, minimal_csv, output_path):
        result = process_employee_data(minimal_csv, output_path)
        assert result["stats"]["valid_records"] == 2
        assert len(result["results"]) == 2


class TestValidation:
    def test_invalid_records_tracked(self, invalid_csv, output_path):
        result = process_employee_data(invalid_csv, output_path)
        # At least the bad salary, bad score, and missing dept should be invalid
        assert result["stats"]["invalid_records"] >= 2

    def test_errors_list_populated(self, invalid_csv, output_path):
        result = process_employee_data(invalid_csv, output_path)
        assert len(result["errors"]) > 0

    def test_valid_records_from_sample(self, sample_input_path, output_path):
        result = process_employee_data(sample_input_path, output_path)
        # Row 12 has invalid score, row 18 has missing salary
        # Row 11 has missing email (optional), row 13 has missing location
        assert result["stats"]["valid_records"] >= 15


class TestTransformations:
    def test_name_splitting(self, minimal_csv, output_path):
        result = process_employee_data(minimal_csv, output_path)
        rec = result["results"][0]
        assert rec["first_name"] == "Alice"
        assert rec["last_name"] == "Johnson"

    def test_salary_band_junior(self, tmp_path):
        """Salary < 60000 = Junior"""
        csv_path = str(tmp_path / "test.csv")
        out = str(tmp_path / "out.csv")
        _write_csv(csv_path, salary="55000")
        result = process_employee_data(csv_path, out)
        assert result["results"][0]["salary_band"] == "Junior"

    def test_salary_band_mid(self, tmp_path):
        """60000 <= salary < 80000 = Mid"""
        csv_path = str(tmp_path / "test.csv")
        out = str(tmp_path / "out.csv")
        _write_csv(csv_path, salary="72000")
        result = process_employee_data(csv_path, out)
        assert result["results"][0]["salary_band"] == "Mid"

    def test_salary_band_senior(self, tmp_path):
        """80000 <= salary < 100000 = Senior"""
        csv_path = str(tmp_path / "test.csv")
        out = str(tmp_path / "out.csv")
        _write_csv(csv_path, salary="95000")
        result = process_employee_data(csv_path, out)
        assert result["results"][0]["salary_band"] == "Senior"

    def test_salary_band_staff(self, tmp_path):
        """salary >= 100000 = Staff"""
        csv_path = str(tmp_path / "test.csv")
        out = str(tmp_path / "out.csv")
        _write_csv(csv_path, salary="110000")
        result = process_employee_data(csv_path, out)
        assert result["results"][0]["salary_band"] == "Staff"

    def test_performance_tier_exceptional(self, tmp_path):
        csv_path = str(tmp_path / "test.csv")
        out = str(tmp_path / "out.csv")
        _write_csv(csv_path, performance_score="4.8")
        result = process_employee_data(csv_path, out)
        assert result["results"][0]["performance_tier"] == "Exceptional"

    def test_performance_tier_strong(self, tmp_path):
        csv_path = str(tmp_path / "test.csv")
        out = str(tmp_path / "out.csv")
        _write_csv(csv_path, performance_score="3.8")
        result = process_employee_data(csv_path, out)
        assert result["results"][0]["performance_tier"] == "Strong"

    def test_projected_salary_computed(self, minimal_csv, output_path):
        result = process_employee_data(minimal_csv, output_path)
        rec = result["results"][0]
        assert "projected_salary" in rec
        assert rec["projected_salary"] >= rec["salary"]


class TestEnrichment:
    def test_department_budget_enriched(self, minimal_csv, output_path):
        result = process_employee_data(minimal_csv, output_path)
        rec = result["results"][0]  # Engineering
        assert rec["dept_budget"] == 2000000
        assert rec["dept_headcount_target"] == 25

    def test_department_growth_rate(self, minimal_csv, output_path):
        result = process_employee_data(minimal_csv, output_path)
        rec = result["results"][0]
        assert rec["dept_growth_rate"] == 0.15


class TestDepartmentStats:
    def test_department_stats_present(self, sample_input_path, output_path):
        result = process_employee_data(sample_input_path, output_path)
        assert "departments" in result["stats"]
        assert "Engineering" in result["stats"]["departments"]

    def test_department_avg_salary(self, sample_input_path, output_path):
        result = process_employee_data(sample_input_path, output_path)
        eng = result["stats"]["departments"]["Engineering"]
        assert "avg_salary" in eng
        assert eng["avg_salary"] > 0

    def test_budget_utilization(self, sample_input_path, output_path):
        result = process_employee_data(sample_input_path, output_path)
        eng = result["stats"]["departments"]["Engineering"]
        assert "budget_utilization" in eng
        assert eng["budget_utilization"] > 0


# ---- Helper ----

def _write_csv(path, **overrides):
    """Write a single-row CSV for focused tests."""
    row = {
        "id": "1",
        "name": "Test Person",
        "email": "test@example.com",
        "department": "Engineering",
        "salary": "90000",
        "start_date": "2020-01-01",
        "performance_score": "4.0",
        "location": "New York",
    }
    row.update(overrides)
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
