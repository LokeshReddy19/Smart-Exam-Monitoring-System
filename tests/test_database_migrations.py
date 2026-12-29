import unittest

from sqlalchemy import create_engine, inspect

from app.database.migrations import ensure_exam_score_columns


class ExamScoreMigrationTests(unittest.TestCase):
    def test_adds_score_columns_to_existing_session_table(self):
        engine = create_engine("sqlite://")
        with engine.begin() as connection:
            connection.exec_driver_sql(
                "CREATE TABLE exam_sessions (id INTEGER PRIMARY KEY)"
            )

        ensure_exam_score_columns(engine)
        column_names = {
            column["name"]
            for column in inspect(engine).get_columns("exam_sessions")
        }

        self.assertIn("exam_score", column_names)
        self.assertIn("exam_score_total", column_names)
        engine.dispose()


if __name__ == "__main__":
    unittest.main()
