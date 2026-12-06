"""Unit tests for the Group 5 StudentDatabase module."""

import tempfile
import unittest
from pathlib import Path

from database import DuplicateRecordError, StudentDatabase, ValidationError


class TestStudentDatabase(unittest.TestCase):
    def setUp(self) -> None:
        self.db = StudentDatabase(":memory:")

    def tearDown(self) -> None:
        self.db.close()

    def test_add_and_retrieve_student(self) -> None:
        created = self.db.add_student(
            reg_number="g5-101",
            first_name="Alice",
            last_name="Kamau",
            course="Computer Science",
            year_of_study=2,
            email="Alice.Kamau@Example.Edu",
            phone="0700111222",
            gpa=3.75,
        )

        self.assertEqual(created["reg_number"], "G5-101")
        self.assertEqual(created["email"], "alice.kamau@example.edu")
        self.assertEqual(created["gpa"], 3.75)

        by_id = self.db.get_student_by_id(created["id"])
        by_reg = self.db.get_student_by_reg_number("G5-101")
        self.assertEqual(by_id, created)
        self.assertEqual(by_reg, created)

    def test_duplicate_reg_number_or_email_raises(self) -> None:
        self.db.add_student(
            reg_number="G5-101",
            first_name="Alice",
            last_name="Kamau",
            course="Computer Science",
            year_of_study=2,
            email="alice@example.edu",
        )

        with self.assertRaises(DuplicateRecordError):
            self.db.add_student(
                reg_number="G5-101",
                first_name="Bob",
                last_name="Njoroge",
                course="IT",
                year_of_study=1,
            )

        with self.assertRaises(DuplicateRecordError):
            self.db.add_student(
                reg_number="G5-102",
                first_name="Bob",
                last_name="Njoroge",
                course="IT",
                year_of_study=1,
                email="alice@example.edu",
            )

    def test_validation_errors(self) -> None:
        with self.assertRaises(ValidationError):
            self.db.add_student("", "A", "B", "CS", 1)

        with self.assertRaises(ValidationError):
            self.db.add_student("G5-1", "A", "B", "CS", 7)

        with self.assertRaises(ValidationError):
            self.db.add_student("G5-1", "A", "B", "CS", 2, gpa=4.5)

        with self.assertRaises(ValidationError):
            self.db.add_student("G5-1", "A", "B", "CS", 2, email="invalid-email")

    def test_search_filter_and_summary(self) -> None:
        self.db.seed_sample_data()
        self.assertEqual(self.db.count_students(), 5)
        self.assertEqual(self.db.seed_sample_data(), 0)

        matches = self.db.search_students("Computer Science")
        self.assertEqual(len(matches), 2)

        filtered = self.db.filter_students(course="computer science", year_of_study=1)
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0]["reg_number"], "G5-004")

        summary = self.db.get_course_summary()
        cs_row = next(row for row in summary if row["course"] == "Computer Science")
        self.assertEqual(cs_row["student_count"], 2)
        self.assertEqual(cs_row["average_gpa"], 3.4)

    def test_update_and_delete_student(self) -> None:
        created = self.db.add_student(
            reg_number="G5-200",
            first_name="John",
            last_name="Mwangi",
            course="Software Engineering",
            year_of_study=1,
        )

        updated = self.db.update_student(
            created["id"],
            year_of_study=2,
            gpa=3.55,
            phone="0799888777",
        )
        self.assertIsNotNone(updated)
        assert updated is not None
        self.assertEqual(updated["year_of_study"], 2)
        self.assertEqual(updated["gpa"], 3.55)
        self.assertEqual(updated["phone"], "0799888777")

        self.assertIsNone(self.db.update_student(99999, year_of_study=3))
        self.assertTrue(self.db.delete_student(created["id"]))
        self.assertFalse(self.db.delete_student(created["id"]))
        self.assertIsNone(self.db.get_student_by_id(created["id"]))

    def test_file_persistence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_file = Path(tmp_dir) / "test_students.db"
            with StudentDatabase(db_file) as db1:
                db1.add_student("G5-300", "Mary", "Atieno", "Data Science", 3)

            with StudentDatabase(db_file) as db2:
                found = db2.get_student_by_reg_number("G5-300")
                self.assertIsNotNone(found)
                assert found is not None
                self.assertEqual(found["first_name"], "Mary")


if __name__ == "__main__":
    unittest.main()
