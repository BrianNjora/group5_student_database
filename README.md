# Group 5 Student Database (Database Layer)

SQLite database module (`sqlite3`, standard library only) prepared for the Group 5 CAT 2 Student Database application.

## Files

- `database.py` — `StudentDatabase` class, schema initialization, input validation, CRUD/search/filter operations, and sample data seeding.
- `test_database.py` — Unit tests covering storage, retrieval, validation, updates, deletes, and file persistence.
- `students.db` — Local SQLite database file created automatically when `StudentDatabase()` runs.

## `students` Table Schema

| Column | Type | Constraints |
| --- | --- | --- |
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` |
| `reg_number` | `TEXT` | `NOT NULL UNIQUE` (normalized uppercase) |
| `first_name` | `TEXT` | `NOT NULL` |
| `last_name` | `TEXT` | `NOT NULL` |
| `email` | `TEXT` | `UNIQUE` (optional, normalized lowercase) |
| `phone` | `TEXT` | Optional |
| `course` | `TEXT` | `NOT NULL` |
| `year_of_study` | `INTEGER` | `NOT NULL CHECK (year_of_study BETWEEN 1 AND 6)` |
| `gpa` | `REAL` | Optional, `0.0` to `4.0` |
| `created_at` | `TEXT` | `DEFAULT CURRENT_TIMESTAMP` |
| `updated_at` | `TEXT` | `DEFAULT CURRENT_TIMESTAMP` |

## Backend Integration Guide

Your backend teammate can import `StudentDatabase` and custom exceptions directly from `database.py`:

```python
from database import StudentDatabase, ValidationError, DuplicateRecordError

db = StudentDatabase()  # connects to students.db and creates tables if missing

# Store a student (returns the saved student dict)
student = db.add_student(
    reg_number="G5-010",
    first_name="Samuel",
    last_name="Kariuki",
    course="Computer Science",
    year_of_study=2,
    email="samuel@example.edu",
    phone="0712345678",
    gpa=3.6,
)

# Retrieve students (returns dict or list[dict])
all_students = db.get_all_students()
one_student = db.get_student_by_reg_number("G5-010")
matches = db.search_students("Computer")
filtered = db.filter_students(course="Computer Science", year_of_study=2)
summary = db.get_course_summary()

# Update / Delete
updated = db.update_student(student["id"], year_of_study=3, gpa=3.75)
deleted = db.delete_student(student["id"])

db.close()
```

## Running Tests and Demo Seed

```powershell
python -m unittest test_database.py -v
python database.py
```
