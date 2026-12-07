from models import Filters, Intent, SearchResponse
from services.metadata_repository import image_to_dict

GROUP_LABELS = {"group_by_category": "categoria", "group_by_origin": "origem"}


def describe(filters: Filters) -> str:
    """Filters as a Portuguese phrase: ' de água obtidas por drone'."""
    parts = []
    if filters.categories:
        parts.append("de " + " ou ".join(filters.categories))
    if filters.origins:
        parts.append("obtidas por " + " ou ".join(filters.origins))
    if filters.dates:
        parts.append("de " + ", ".join(d.strftime("%d/%m/%Y") for d in filters.dates))
    elif filters.years:
        parts.append("de " + ", ".join(str(y) for y in filters.years))
    return (" " + " ".join(parts)) if parts else ""


def has_filters(filters: Filters) -> bool:
    return bool(filters.categories or filters.origins or filters.dates or filters.years)


def plural(total: int) -> str:
    return "imagem" if total == 1 else "imagens"


class ResponseFormatter:
    """Turns the rows returned by an intent's SQL into the text answer and image list."""

    def format(self, intent: Intent, rows: list[tuple], filters: Filters) -> SearchResponse:
        text = describe(filters)

        if intent.kind == "count":
            total = int(rows[0][0]) if rows else 0
            if not has_filters(filters):
                suffix = "" if total == 1 else "s"
                return SearchResponse(answer=f"No total, há {total} {plural(total)} cadastrada{suffix}.")
            return SearchResponse(answer=f"Há {total} {plural(total)}{text}.")

        if intent.kind == "group":
            if not rows:
                return SearchResponse(answer=f"Não encontrei imagens{text}.")
            label = GROUP_LABELS.get(intent.name, "grupo")
            listed = ", ".join(f"{value}: {int(total)}" for value, total in rows)
            return SearchResponse(answer=f"Imagens{text} por {label}: {listed}.")

        # list
        images = [image_to_dict(row) for row in rows]
        if not images:
            return SearchResponse(answer=f"Não encontrei imagens{text}.")
        if intent.name == "most_recent":
            return SearchResponse(answer=f"A imagem mais recente{text} é de {images[0]['date']}.", images=images)
        return SearchResponse(answer=f"Encontrei {len(images)} {plural(len(images))}{text}.", images=images)
