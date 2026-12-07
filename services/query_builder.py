from models import Filters, Intent


class QueryBuilder:
    """
    Fills the {where} placeholder of an intent's SQL with the filters.

    The SQL is parameterized: the filter values go in `params` (psycopg
    placeholders), never concatenated into the string (prevents SQL injection).
    """

    def build(self, intent: Intent, filters: Filters) -> tuple[str, dict]:
        conditions: list[str] = []
        params: dict = {}

        if filters.categories:
            conditions.append("category = ANY(%(categories)s)")
            params["categories"] = list(filters.categories)
        if filters.origins:
            conditions.append("origin = ANY(%(origins)s)")
            params["origins"] = list(filters.origins)
        if filters.dates:
            # a full date is more specific than its year, so the years are not added
            conditions.append("date = ANY(%(dates)s)")
            params["dates"] = list(filters.dates)
        elif filters.years:
            conditions.append("EXTRACT(YEAR FROM date)::int = ANY(%(years)s)")
            params["years"] = list(filters.years)

        where = ("WHERE " + " AND ".join(conditions)) if conditions else ""
        sql = " ".join(intent.query.replace("{where}", where).split())  # drops the gap of an empty WHERE
        return sql, params
