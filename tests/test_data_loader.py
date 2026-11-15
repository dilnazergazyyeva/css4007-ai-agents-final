import unittest

from src.data_loader import DataError, get_student_courses, load_data, sort_deadlines, validate_student_id


class DataLoaderTests(unittest.TestCase):
    def setUp(self):
        self.data = load_data()

    def test_student_has_courses(self):
        self.assertEqual(len(get_student_courses(self.data, "S001")), 3)

    def test_unknown_student(self):
        with self.assertRaises(DataError):
            get_student_courses(self.data, "S999")

    def test_bad_id_format(self):
        for bad in ["", "abc", "S1", "s001", None, 5]:
            with self.assertRaises(DataError):
                validate_student_id(bad)

    def test_deadlines_sorted(self):
        dates = [d["date"] for d in sort_deadlines(get_student_courses(self.data, "S001"))]
        self.assertEqual(dates, sorted(dates))

    def test_course_without_deadlines(self):
        self.assertEqual(sort_deadlines(get_student_courses(self.data, "S003")), [])


if __name__ == "__main__":
    unittest.main()
