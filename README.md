# Data Pipeline Refactoring Challenge

## Problem

You have a monolithic data processing script (`pipeline.py`) that reads employee CSV data, validates fields, transforms values, enriches with department budget data, computes analytics, and writes the final output — all in a single ~250-line function with deeply nested conditionals and no error handling.

Your task is to **refactor** this into a clean, staged pipeline with proper separation of concerns.

## Current Structure

```
pipeline.py              ← Everything in process_employee_data() (~250 lines)
data/sample_input.csv    ← Sample employee data (20 records)
```

## Target Architecture

Refactor into independent, testable stages:

```
pipeline.py              ← Thin orchestrator that chains stages together
stages/                  ← (or similar module structure)
  reader.py              ← CSV reading and parsing
  validator.py           ← Field validation and error tracking
  transformer.py         ← Salary bands, performance tiers, raise calculations
  enricher.py            ← Department budget enrichment (API mock)
  writer.py              ← CSV output writing
  aggregator.py          ← Department statistics computation
models.py                ← Data models / Pydantic schemas (optional but recommended)
```

## Requirements

1. **Split into stages** — each pipeline stage in its own module/class
2. **No function over 50 lines** — decompose large functions
3. **Add type hints** — at least 50% of functions must have return type annotations
4. **Add error handling** — use try/except, custom exceptions, or Pydantic validation
5. **Keep pipeline.py thin** — under 80 lines of code, orchestrating the stages
6. **All existing tests must pass** — the `process_employee_data()` function must still work with the same signature and return the same output format
7. **Do not modify** `data/sample_input.csv` or `conftest.py`

## Running Tests

```bash
pip install -r requirements.txt
pytest tests/visible/ -v
```

## Pipeline Stages

### 1. Reader
Read CSV file, return list of raw row dictionaries.

### 2. Validator
Validate each row:
- `id`: required, integer
- `name`: required, must have first + last name
- `email`: optional, must be valid format if present
- `department`: required, must be one of: Engineering, Marketing, Sales, HR, Finance
- `salary`: required, must be positive number
- `start_date`: required, YYYY-MM-DD format
- `performance_score`: optional, 0-5 range if present
- `location`: optional, defaults to "Unknown"

### 3. Transformer
- **Name splitting**: "Alice Johnson" → first_name="Alice", last_name="Johnson"
- **Salary bands**: Junior (<60k), Mid (60-80k), Senior (80-100k), Staff (100k+)
- **Performance tiers**: Exceptional (≥4.5), Strong (≥3.5), Adequate (≥2.5), Needs Improvement (<2.5)
- **Raise calculation**: Based on performance tier and tenure
- **Projected salary**: salary * (1 + raise_pct/100)

### 4. Enricher
Fetch department budget data from `get_department_budget()` mock API.

### 5. Aggregator
Compute per-department statistics: count, avg salary, avg performance, budget utilization, headcount fill rate.

### 6. Writer
Write processed records to output CSV.

## Output Format

The `process_employee_data(input_file, output_file)` function must return:
```python
{
    "results": [...],     # List of processed employee records
    "errors": [...],      # List of validation errors
    "stats": {
        "total_records": int,
        "valid_records": int,
        "invalid_records": int,
        "skipped_records": int,
        "departments": { ... }
    }
}
```

## Tips

- Start by extracting one stage at a time
- Write a simple data class or Pydantic model for employee records
- Use Python's `typing` module for type hints
- Run tests after each extraction to catch regressions
