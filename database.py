"""Database layer for the Group 5 Student Database application.

Uses Python's built-in ``sqlite3`` module so no external packages are
required. Provides ``StudentDatabase`` with parameterized queries, input
validation, and clean dictionary return values for easy integration with
the backend and GUI layers.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "students.db"

_ALLOWED_ORDER_COLUMNS = {
    "id": "id ASC",
    "reg_number": "reg_number ASC",
    "first_name": "first_name ASC, last_name ASC",
    "last_name": "last_name ASC, first_name ASC",
    "course": "course ASC, last_name ASC",
    "year_of_study": "year_of_study ASC, last_name ASC",
    "gpa": "gpa DESC, last_name ASC",
    "created_at": "created_at DESC",
}

_UPDATABLE_FIELDS = frozenset(
    {
        "reg_number",
        "first_name",
        "last_name",
        "email",
        "phone",
        "course",
        "year_of_study",
        "gpa",
    }
)


class DatabaseError(Exception):
    """Base exception for all database-related errors."""


class ValidationError(DatabaseError):
    """Raised when input data fails validation checks."""


class DuplicateRecordError(DatabaseError):
    """Raised when attempting to store a duplicate unique value."""


def _clean_required_text(value: Any, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{field_name} is required and cannot be empty.")
    return value.strip()


def _clean_optional_text(value: Any, field_name: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValidationError(f"{field_name} must be a string.")
    stripped = value.strip()
    return stripped if stripped else None


def _validate_email(value: Any) -> str | None:
    cleaned = _clean_optional_text(value, "email")
    if cleaned is None:
        return None
    if "@" not in cleaned or "." not in cleaned.split("@")[-1]:
        raise ValidationError("email must be a valid email address.")
    return cleaned.lower()


def _validate_year_of_study(value: Any) -> int:
    if isinstance(value, bool):
        raise ValidationError("year_of_study must be an integer between 1 and 6.")
    try:
        year = int(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError("year_of_study must be an integer between 1 and 6.") from exc
    if not 1 <= year <= 6:
        raise ValidationError("year_of_study must be between 1 and 6.")
    return year


def _validate_gpa(value: Any) -> float | None:
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    if isinstance(value, bool):
        raise ValidationError("gpa must be a number between 0.0 and 4.0.")
    try:
        gpa = round(float(value), 2)
    except (TypeError, ValueError) as exc:
        raise ValidationError("gpa must be a number between 0.0 and 4.0.") from exc
    if not 0.0 <= gpa <= 4.0:
        raise ValidationError("gpa must be between 0.0 and 4.0.")
    return gpa


def _row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    return dict(row) if row is not None else None


class StudentDatabase:
    """Manages SQLite storage and retrieval for student records."""

    def __init__(self, db_path: str | Path = DEFAULT_DB_PATH) -> None:
        self.db_path = str(db_path)
        try:
            self._conn = sqlite3.connect(self.db_path)
            self._conn.row_factory = sqlite3.Row
            self._conn.execute("PRAGMA foreign_keys = ON;")
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to connect to database: {exc}") from exc
        self.initialize_tables()

    def __enter__(self) -> StudentDatabase:
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.close()

    def close(self) -> None:
        """Close the underlying SQLite connection."""
        if self._conn is not None:
            self._conn.close()
            self._conn = None  # type: ignore[assignment]

    def initialize_tables(self) -> None:
        """Create the students table and indexes if they do not exist."""
        try:
            with self._conn:
                self._conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS students (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        reg_number TEXT NOT NULL UNIQUE,
                        first_name TEXT NOT NULL,
                        last_name TEXT NOT NULL,
                        email TEXT UNIQUE,
                        phone TEXT,
                        course TEXT NOT NULL,
                        year_of_study INTEGER NOT NULL CHECK (year_of_study BETWEEN 1 AND 6),
                        gpa REAL CHECK (gpa IS NULL OR (gpa >= 0.0 AND gpa <= 4.0)),
                        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                    );
                    """
                )
                self._conn.execute(
                    "CREATE INDEX IF NOT EXISTS idx_students_name "
                    "ON students (last_name, first_name);"
                )
                self._conn.execute(
                    "CREATE INDEX IF NOT EXISTS idx_students_course "
                    "ON students (course);"
                )
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to initialize tables: {exc}") from exc

    def add_student(
        self,
        reg_number: str,
        first_name: str,
        last_name: str,
        course: str,
        year_of_study: int,
        email: str | None = None,
        phone: str | None = None,
        gpa: float | None = None,
    ) -> dict[str, Any]:
        """Store a new student record and return the saved row as a dict."""
        clean_reg = _clean_required_text(reg_number, "reg_number").upper()
        clean_first = _clean_required_text(first_name, "first_name")
        clean_last = _clean_required_text(last_name, "last_name")
        clean_course = _clean_required_text(course, "course")
        clean_year = _validate_year_of_study(year_of_study)
        clean_email = _validate_email(email)
        clean_phone = _clean_optional_text(phone, "phone")
        clean_gpa = _validate_gpa(gpa)

        try:
            with self._conn:
                cursor = self._conn.execute(
                    """
                    INSERT INTO students (
                        reg_number,
                        first_name,
                        last_name,
                        email,
                        phone,
                        course,
                        year_of_study,
                        gpa
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        clean_reg,
                        clean_first,
                        clean_last,
                        clean_email,
                        clean_phone,
                        clean_course,
                        clean_year,
                        clean_gpa,
                    ),
                )
                student_id = cursor.lastrowid
        except sqlite3.IntegrityError as exc:
            raise DuplicateRecordError(
                "A student with that registration number or email already exists."
            ) from exc
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to add student: {exc}") from exc

        record = self.get_student_by_id(student_id)
        if record is None:
            raise DatabaseError("Student was inserted but could not be retrieved.")
        return record

    def get_student_by_id(self, student_id: int) -> dict[str, Any] | None:
        """Retrieve a single student by primary key ID."""
        try:
            row = self._conn.execute(
                "SELECT * FROM students WHERE id = ?;",
                (student_id,),
            ).fetchone()
            return _row_to_dict(row)
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to fetch student by id: {exc}") from exc

    def get_student_by_reg_number(self, reg_number: str) -> dict[str, Any] | None:
        """Retrieve a single student by registration number."""
        clean_reg = _clean_required_text(reg_number, "reg_number").upper()
        try:
            row = self._conn.execute(
                "SELECT * FROM students WHERE reg_number = ?;",
                (clean_reg,),
            ).fetchone()
            return _row_to_dict(row)
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to fetch student by reg_number: {exc}") from exc

    def get_all_students(self, order_by: str = "id") -> list[dict[str, Any]]:
        """Retrieve all students ordered by a whitelisted column."""
        order_clause = _ALLOWED_ORDER_COLUMNS.get(order_by)
        if order_clause is None:
            valid = ", ".join(sorted(_ALLOWED_ORDER_COLUMNS))
            raise ValidationError(f"Invalid order_by '{order_by}'. Choose from: {valid}")
        try:
            rows = self._conn.execute(
                f"SELECT * FROM students ORDER BY {order_clause};"
            ).fetchall()
            return [dict(row) for row in rows]
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to fetch students: {exc}") from exc

    def search_students(self, query: str) -> list[dict[str, Any]]:
        """Search students by reg number, name, email, or course."""
        if not isinstance(query, str) or not query.strip():
            return self.get_all_students()
        pattern = f"%{query.strip()}%"
        try:
            rows = self._conn.execute(
                """
                SELECT * FROM students
                WHERE reg_number LIKE ?
                   OR first_name LIKE ?
                   OR last_name LIKE ?
                   OR email LIKE ?
                   OR course LIKE ?
                ORDER BY last_name ASC, first_name ASC;
                """,
                (pattern, pattern, pattern, pattern, pattern),
            ).fetchall()
            return [dict(row) for row in rows]
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to search students: {exc}") from exc

    def filter_students(
        self,
        course: str | None = None,
        year_of_study: int | None = None,
    ) -> list[dict[str, Any]]:
        """Filter students by course and/or year of study."""
        conditions: list[str] = []
        params: list[Any] = []

        if course is not None and course.strip():
            conditions.append("LOWER(course) = LOWER(?)")
            params.append(course.strip())

        if year_of_study is not None:
            conditions.append("year_of_study = ?")
            params.append(_validate_year_of_study(year_of_study))

        where_sql = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        try:
            rows = self._conn.execute(
                f"SELECT * FROM students {where_sql} ORDER BY id ASC;",
                params,
            ).fetchall()
            return [dict(row) for row in rows]
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to filter students: {exc}") from exc

    def update_student(self, student_id: int, **updates: Any) -> dict[str, Any] | None:
        """Update allowed fields on a student record and return the updated dict."""
        if not updates:
            raise ValidationError("Provide at least one field to update.")

        unknown = set(updates) - _UPDATABLE_FIELDS
        if unknown:
            raise ValidationError(f"Unsupported update field(s): {', '.join(sorted(unknown))}")

        validators = {
            "reg_number": lambda v: _clean_required_text(v, "reg_number").upper(),
            "first_name": lambda v: _clean_required_text(v, "first_name"),
            "last_name": lambda v: _clean_required_text(v, "last_name"),
            "course": lambda v: _clean_required_text(v, "course"),
            "email": _validate_email,
            "phone": lambda v: _clean_optional_text(v, "phone"),
            "year_of_study": _validate_year_of_study,
            "gpa": _validate_gpa,
        }

        cleaned_updates = {
            field: validators[field](value) for field, value in updates.items()
        }
        assignments = ", ".join(f"{field} = ?" for field in cleaned_updates)
        params = list(cleaned_updates.values()) + [student_id]

        try:
            with self._conn:
                cursor = self._conn.execute(
                    f"""
                    UPDATE students
                    SET {assignments}, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?;
                    """,
                    params,
                )
            if cursor.rowcount == 0:
                return None
        except sqlite3.IntegrityError as exc:
            raise DuplicateRecordError(
                "Update conflicts with an existing registration number or email."
            ) from exc
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to update student: {exc}") from exc

        return self.get_student_by_id(student_id)

    def delete_student(self, student_id: int) -> bool:
        """Delete a student by ID. Returns True if a row was deleted."""
        try:
            with self._conn:
                cursor = self._conn.execute(
                    "DELETE FROM students WHERE id = ?;",
                    (student_id,),
                )
            return cursor.rowcount > 0
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to delete student: {exc}") from exc

    def count_students(self) -> int:
        """Return the total number of stored student records."""
        try:
            row = self._conn.execute("SELECT COUNT(*) AS total FROM students;").fetchone()
            return int(row["total"]) if row else 0
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to count students: {exc}") from exc

    def get_course_summary(self) -> list[dict[str, Any]]:
        """Return student counts and average GPA grouped by course."""
        try:
            rows = self._conn.execute(
                """
                SELECT
                    course,
                    COUNT(*) AS student_count,
                    ROUND(AVG(gpa), 2) AS average_gpa
                FROM students
                GROUP BY course
                ORDER BY student_count DESC, course ASC;
                """
            ).fetchall()
            return [dict(row) for row in rows]
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to generate course summary: {exc}") from exc

    def seed_sample_data(self) -> int:
        """Insert sample students if the database is empty. Returns rows added."""
        if self.count_students() > 0:
            return 0

        samples = [
            ("G5-001", "Amina", "Wanjiku", "Computer Science", 2, "amina.wanjiku@example.edu", "0712345601", 3.65),
            ("G5-002", "Brian", "Otieno", "Software Engineering", 2, "brian.otieno@example.edu", "0712345602", 3.40),
            ("G5-003", "Faith", "Mutua", "Information Technology", 3, "faith.mutua@example.edu", "0712345603", 3.82),
            ("G5-004", "Daniel", "Kiprop", "Computer Science", 1, "daniel.kiprop@example.edu", "0712345604", 3.15),
            ("G5-005", "Grace", "Muthoni", "Data Science", 4, "grace.muthoni@example.edu", "0712345605", 3.90),
        ]

        for reg, first, last, course, year, email, phone, gpa in samples:
            self.add_student(
                reg_number=reg,
                first_name=first,
                last_name=last,
                course=course,
                year_of_study=year,
                email=email,
                phone=phone,
                gpa=gpa,
            )
        return len(samples)


if __name__ == "__main__":
    with StudentDatabase() as db:
        inserted = db.seed_sample_data()
        print(f"Database ready at: {db.db_path}")
        print(f"Sample rows inserted: {inserted}")
        print(f"Total students stored: {db.count_students()}")
        for student in db.get_all_students():
            print(
                f"  [{student['id']}] {student['reg_number']} - "
                f"{student['first_name']} {student['last_name']} "
                f"({student['course']}, Year {student['year_of_study']})"
            )
