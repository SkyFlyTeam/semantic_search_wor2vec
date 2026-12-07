"""
Read access to PostgreSQL: the image catalog (metadata_table) and the
reference intents (intent + intent_example).
"""

from datetime import date

import psycopg

from models import Intent

IMAGE_COLUMNS = "id, category, date, origin, path"


def image_to_dict(row: tuple) -> dict:
    """Database row -> JSON-friendly image record (date shown as dd/mm/yyyy)."""
    image_id, category, image_date, origin, path = row
    return {
        "id": image_id,
        "category": category,
        "date": image_date.strftime("%d/%m/%Y") if isinstance(image_date, date) else str(image_date),
        "origin": origin,
        "path": path,
        "url": f"/images/{image_id}",
    }


class MetadataRepository:
    def __init__(self, dsn: str):
        self.dsn = dsn

    def run(self, sql: str, params: dict | None = None) -> list[tuple]:
        """
        Runs a parameterized query and returns its rows. Values must go in
        `params` (%(name)s placeholders), never concatenated into the SQL.
        """
        with psycopg.connect(self.dsn, connect_timeout=3) as conn:
            return conn.execute(sql, params or {}).fetchall()

    def get_intents(self) -> list[Intent]:
        """Reference intents with their example sentences, in insertion order."""
        rows = self.run(
            "SELECT i.id, i.name, i.query, i.kind, e.text "
            "FROM intent i JOIN intent_example e ON e.intent_id = i.id "
            "ORDER BY i.id, e.id"
        )
        intents: dict[int, Intent] = {}
        for intent_id, name, query, kind, text in rows:
            intent = intents.setdefault(intent_id, Intent(id=intent_id, name=name, examples=[], query=query, kind=kind))
            intent.examples.append(text)
        return list(intents.values())

    def list_images(self) -> list[dict]:
        """Whole catalog, newest first."""
        sql = f"SELECT {IMAGE_COLUMNS} FROM metadata_table ORDER BY date DESC, id DESC"
        return [image_to_dict(row) for row in self.run(sql)]

    def get_image_path(self, image_id: int) -> str | None:
        rows = self.run("SELECT path FROM metadata_table WHERE id = %(id)s", {"id": image_id})
        return rows[0][0] if rows else None
