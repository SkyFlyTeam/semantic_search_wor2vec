from datetime import date

import pytest

from models import Filters, Intent
from services.query_builder import QueryBuilder


def make_intent(query="SELECT count(*) FROM metadata_table {where}"):
    return Intent(id=1, name="count_images", examples=[], query=query, kind="count")


@pytest.fixture
def builder():
    return QueryBuilder()


def test_build_without_filters_removes_the_placeholder(builder):
    sql, params = builder.build(make_intent(), Filters())
    assert sql == "SELECT count(*) FROM metadata_table"
    assert params == {}


def test_build_keeps_the_rest_of_the_query(builder):
    intent = make_intent("SELECT category, count(*) FROM metadata_table {where} GROUP BY category")
    sql, _ = builder.build(intent, Filters(categories=["água"]))
    assert sql == "SELECT category, count(*) FROM metadata_table WHERE category = ANY(%(categories)s) GROUP BY category"


def test_build_puts_values_in_params_not_in_the_sql(builder):
    sql, params = builder.build(make_intent(), Filters(categories=["água'; DROP TABLE x; --"], origins=["drone"]))
    assert "DROP" not in sql
    assert sql.endswith("WHERE category = ANY(%(categories)s) AND origin = ANY(%(origins)s)")
    assert params == {"categories": ["água'; DROP TABLE x; --"], "origins": ["drone"]}


def test_build_uses_years_when_there_is_no_full_date(builder):
    sql, params = builder.build(make_intent(), Filters(years=[2025]))
    assert "EXTRACT(YEAR FROM date)::int = ANY(%(years)s)" in sql
    assert params == {"years": [2025]}


def test_build_prefers_full_dates_over_years(builder):
    sql, params = builder.build(make_intent(), Filters(dates=[date(2025, 10, 12)], years=[2025]))
    assert "date = ANY(%(dates)s)" in sql
    assert "years" not in params
