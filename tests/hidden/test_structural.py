"""Hidden structural tests — verify the refactoring was done properly."""
import os
import ast
import inspect
import csv
import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestModuleStructure:
    """Verify the code has been split into proper modules."""

    def test_pipeline_py_is_not_monolithic(self):
        """pipeline.py should be significantly smaller after refactoring."""
        path = os.path.join(PROJECT_ROOT, "pipeline.py")
        with open(path) as f:
            lines = f.readlines()
        code_lines = [l for l in lines if l.strip() and not l.strip().startswith("#")]
        assert len(code_lines) <= 80, (
            f"pipeline.py still has {len(code_lines)} code lines — "
            "expected <= 80 after extracting stages into separate modules."
        )

    def test_has_multiple_modules(self):
        """There should be at least 3 new Python modules beyond pipeline.py."""
        py_files = []
        for root, dirs, files in os.walk(PROJECT_ROOT):
            # Skip test directories, __pycache__, hidden dirs
            dirs[:] = [d for d in dirs if not d.startswith((".", "__")) and d != "tests"]
            for f in files:
                if f.endswith(".py") and f != "conftest.py":
                    py_files.append(os.path.relpath(os.path.join(root, f), PROJECT_ROOT))
        # Should have pipeline.py + at least 3 stage modules
        assert len(py_files) >= 4, (
            f"Found only {len(py_files)} Python files: {py_files}. "
            "Expected at least 4 (pipeline.py + reader + transformer + validator or similar)."
        )


class TestFunctionSize:
    """Verify functions are properly decomposed."""

    def test_no_function_exceeds_50_lines(self):
        """All functions should be under 50 lines."""
        violations = []
        for root, dirs, files in os.walk(PROJECT_ROOT):
            dirs[:] = [d for d in dirs if not d.startswith((".", "__")) and d != "tests"]
            for fname in files:
                if not fname.endswith(".py") or fname == "conftest.py":
                    continue
                filepath = os.path.join(root, fname)
                try:
                    with open(filepath) as f:
                        source = f.read()
                    tree = ast.parse(source)
                except SyntaxError:
                    continue

                for node in ast.walk(tree):
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        func_lines = node.end_lineno - node.lineno + 1
                        if func_lines > 50:
                            rel_path = os.path.relpath(filepath, PROJECT_ROOT)
                            violations.append(
                                f"{rel_path}:{node.name} ({func_lines} lines)"
                            )

        assert not violations, (
            f"Functions exceeding 50 lines:\n" + "\n".join(f"  - {v}" for v in violations)
        )


class TestErrorHandling:
    """Verify proper error handling is implemented."""

    def test_has_custom_exceptions_or_error_types(self):
        """Code should define or use structured error handling."""
        found_error_handling = False
        for root, dirs, files in os.walk(PROJECT_ROOT):
            dirs[:] = [d for d in dirs if not d.startswith((".", "__")) and d != "tests"]
            for fname in files:
                if not fname.endswith(".py") or fname == "conftest.py":
                    continue
                filepath = os.path.join(root, fname)
                with open(filepath) as f:
                    content = f.read()
                # Look for custom exception classes or structured error handling
                if ("class " in content and "Error" in content) or \
                   ("class " in content and "Exception" in content) or \
                   ("raise " in content) or \
                   ("ValidationError" in content) or \
                   ("try:" in content and "except" in content):
                    found_error_handling = True
                    break
            if found_error_handling:
                break
        assert found_error_handling, (
            "No structured error handling found. Add try/except blocks, "
            "custom exceptions, or Pydantic validation."
        )

    def test_type_hints_used(self):
        """Functions should have type hints."""
        hint_count = 0
        func_count = 0
        for root, dirs, files in os.walk(PROJECT_ROOT):
            dirs[:] = [d for d in dirs if not d.startswith((".", "__")) and d != "tests"]
            for fname in files:
                if not fname.endswith(".py") or fname == "conftest.py":
                    continue
                filepath = os.path.join(root, fname)
                try:
                    with open(filepath) as f:
                        source = f.read()
                    tree = ast.parse(source)
                except SyntaxError:
                    continue
                for node in ast.walk(tree):
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        func_count += 1
                        if node.returns is not None:
                            hint_count += 1

        if func_count > 0:
            ratio = hint_count / func_count
            assert ratio >= 0.5, (
                f"Only {hint_count}/{func_count} functions have return type hints. "
                "Add type hints to at least 50% of functions."
            )


class TestStagesAreTestable:
    """Each pipeline stage should be independently callable."""

    def test_can_import_pipeline(self):
        """pipeline.py should still be importable and have process_employee_data."""
        from pipeline import process_employee_data
        assert callable(process_employee_data)

    def test_pipeline_still_produces_correct_output(self, sample_input_path, output_path):
        """Full pipeline should produce the same results after refactoring."""
        from pipeline import process_employee_data
        result = process_employee_data(sample_input_path, output_path)

        assert result["stats"]["total_records"] == 20
        assert result["stats"]["valid_records"] >= 15
        assert len(result["results"]) == result["stats"]["valid_records"]

        # Check a known record
        alice = next((r for r in result["results"] if r.get("first_name") == "Alice"), None)
        assert alice is not None
        assert alice["last_name"] == "Johnson"
        assert alice["department"] == "Engineering"
        assert alice["salary"] == 95000
        assert alice["salary_band"] == "Senior"

        # Check department stats
        eng = result["stats"]["departments"]["Engineering"]
        assert eng["count"] >= 5
        assert eng["avg_salary"] > 0
        assert eng["budget_utilization"] > 0

    def test_output_csv_matches(self, sample_input_path, output_path):
        """Output CSV should have all valid records."""
        from pipeline import process_employee_data
        result = process_employee_data(sample_input_path, output_path)

        with open(output_path) as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        assert len(rows) == result["stats"]["valid_records"]
