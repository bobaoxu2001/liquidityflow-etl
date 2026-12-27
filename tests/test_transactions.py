import pandas as pd
import pytest
from sqlalchemy.exc import SQLAlchemyError

from src.db import execute_sql, query_dataframe
from src.etl.load_warehouse import replace_snapshot


def snapshot(engine):
    return query_dataframe(
        "SELECT id FROM ods.a UNION ALL SELECT id FROM ods.b ORDER BY id", engine=engine,
    ).id.tolist()


def test_rollback_across_groups_and_read_your_writes(isolated_engine):
    execute_sql("CREATE SCHEMA ods", engine=isolated_engine)
    execute_sql("CREATE TABLE ods.a AS SELECT 1 AS id", engine=isolated_engine)
    execute_sql("CREATE TABLE ods.b AS SELECT 2 AS id", engine=isolated_engine)
    with pytest.raises(SQLAlchemyError):
        with isolated_engine.begin() as conn:
            replace_snapshot({"a": pd.DataFrame({"id": [3]})}, "ods", conn)
            assert snapshot(conn) == [2, 3]
            replace_snapshot({"b": pd.DataFrame({"unknown": [4]})}, "ods", conn)
    assert snapshot(isolated_engine) == [1, 2]
    assert replace_snapshot({"b": pd.DataFrame({"id": [4]})}, "ods", isolated_engine) == 1
    assert snapshot(isolated_engine) == [1, 4]
