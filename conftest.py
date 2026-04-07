"""Shared pytest fixtures for pipeline tests."""
import os
import csv
import tempfile
import pytest


SAMPLE_DATA_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "data", "sample_input.csv"
)


@pytest.fixture
def sample_input_path():
    """Path to the sample input CSV."""
    return SAMPLE_DATA_PATH


@pytest.fixture
def output_path(tmp_path):
    """Temporary output file path."""
    return str(tmp_path / "output.csv")


@pytest.fixture
def minimal_csv(tmp_path):
    """Create a minimal valid CSV for focused tests."""
    path = str(tmp_path / "minimal.csv")
    rows = [
        {
            "id": "1",
            "name": "Alice Johnson",
            "email": "alice@example.com",
            "department": "Engineering",
            "salary": "95000",
            "start_date": "2020-03-15",
            "performance_score": "4.2",
            "location": "New York",
        },
        {
            "id": "2",
            "name": "Bob Smith",
            "email": "bob@example.com",
            "department": "Marketing",
            "salary": "72000",
            "start_date": "2019-07-22",
            "performance_score": "3.8",
            "location": "San Francisco",
        },
    ]
    fieldnames = list(rows[0].keys())
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return path


@pytest.fixture
def invalid_csv(tmp_path):
    """Create a CSV with various invalid records."""
    path = str(tmp_path / "invalid.csv")
    rows = [
        # Missing email (optional — should be skipped/warned, not error)
        {"id": "1", "name": "No Email", "email": "", "department": "Engineering",
         "salary": "90000", "start_date": "2020-01-01", "performance_score": "4.0", "location": "NY"},
        # Invalid salary
        {"id": "2", "name": "Bad Salary", "email": "x@y.com", "department": "Sales",
         "salary": "abc", "start_date": "2020-01-01", "performance_score": "3.0", "location": "NY"},
        # Invalid performance score
        {"id": "3", "name": "Bad Score", "email": "z@y.com", "department": "HR",
         "salary": "65000", "start_date": "2020-01-01", "performance_score": "invalid", "location": "NY"},
        # Missing department
        {"id": "4", "name": "No Dept", "email": "a@b.com", "department": "",
         "salary": "70000", "start_date": "2020-01-01", "performance_score": "3.5", "location": "NY"},
    ]
    fieldnames = list(rows[0].keys())
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return path
