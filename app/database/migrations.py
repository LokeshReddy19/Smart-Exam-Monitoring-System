from sqlalchemy import Engine, inspect, text


def ensure_exam_score_columns(engine: Engine) -> None:
    with engine.begin() as connection:
        column_names = {
            column["name"]
            for column in inspect(connection).get_columns("exam_sessions")
        }
        for column_name in ("exam_score", "exam_score_total"):
            if column_name not in column_names:
                connection.execute(
                    text(f"ALTER TABLE exam_sessions ADD COLUMN {column_name} INTEGER")
                )
