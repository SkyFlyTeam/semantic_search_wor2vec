"""
Read access to the image catalog (metadata_table).

Only the methods the web controller needs for now. The rest of the
MetadataRepository from the UML (run, get_intents, get_origins) belongs to
the search engine task.
"""

from datetime import date

import psycopg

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

    def _fetch(self, sql: str, params: dict | None = None) -> list[tuple]:
        with psycopg.connect(self.dsn, connect_timeout=3) as conn:
            return conn.execute(sql, params or {}).fetchall()

    def list_images(self, where: str = "", params: dict | None = None, order: str = "date DESC, id DESC") -> list[dict]:
        """
        Images of the catalog. `where` must use placeholders (%(name)s) and the
        values go in `params`, never concatenated into the SQL.
        """
        sql = f"SELECT {IMAGE_COLUMNS} FROM metadata_table {where} ORDER BY {order}"
        return [image_to_dict(row) for row in self._fetch(sql, params)]

    def count_images(self, where: str = "", params: dict | None = None) -> int:
        return int(self._fetch(f"SELECT count(*) FROM metadata_table {where}", params)[0][0])

    def count_by(self, column: str, where: str = "", params: dict | None = None) -> list[tuple[str, int]]:
        if column not in ("category", "origin"):
            raise ValueError(f"Cannot group by '{column}'")
        sql = f"SELECT {column}, count(*) FROM metadata_table {where} GROUP BY {column} ORDER BY {column}"
        return [(value, int(total)) for value, total in self._fetch(sql, params)]

    def get_image_path(self, image_id: int) -> str | None:
        rows = self._fetch("SELECT path FROM metadata_table WHERE id = %(id)s", {"id": image_id})
        return rows[0][0] if rows else None
