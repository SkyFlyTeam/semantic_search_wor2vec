"""
⚠️  MOCK — ARQUIVO TEMPORÁRIO. TROCAR PELO MOTOR REAL E APAGAR ESTE ARQUIVO.

TODO(trocar para o real): este motor NÃO usa Word2Vec nem cosseno de verdade.
Ele só existe para o frontend funcionar enquanto o SearchEngine não fica
pronto. A troca é feita em app.py (procure por "MOCK").

TEMPORARY search engine used while the real SearchEngine is not ready.

It has the same interface as the SearchEngine of the UML
(search(text) -> SearchResponse), so the web controller and the front-end can
be built and demonstrated now. When the real engine is merged, only the line
that creates the engine in app.py changes.

What is real here: the answer, the images and the counts come from
PostgreSQL. What is simulated: the NLP debug data (tokens, embedding, cosine
scores). The response says so with debug["mock"] = True and the page shows a
warning banner.
"""

import hashlib
import re
import unicodedata
from datetime import date

from models import SearchResponse
from services.metadata_repository import MetadataRepository

THRESHOLD = 0.6
EMBEDDING_DIMENSIONS = 50

STOPWORDS = {
    "a", "o", "as", "os", "de", "da", "do", "das", "dos", "em", "na", "no", "nas", "nos",
    "por", "para", "com", "e", "ou", "um", "uma", "que", "me", "se", "há", "ha", "tem",
    "estão", "estao", "são", "sao", "foram", "é", "eu", "quero", "ver",
}

CATEGORIES = {
    "vegetação": "vegetação", "vegetacao": "vegetação", "floresta": "vegetação", "mata": "vegetação",
    "água": "água", "agua": "água", "rio": "água", "lago": "água", "mar": "água",
    "solo": "solo exposto", "exposto": "solo exposto",
}
ORIGINS = {
    "satélite": "satélite", "satelite": "satélite", "satélites": "satélite",
    "drone": "drone", "drones": "drone",
}

# Reference intents (same idea as the intent / intent_example tables).
INTENTS = {
    "count_all": ("count", ["quantas imagens estão catalogadas", "há quantas imagens"]),
    "count_filtered": ("count", ["quantas imagens de vegetação existem", "quantas imagens de drone"]),
    "list_filtered": ("list", ["quais imagens possuem vegetação", "mostre imagens de água"]),
    "list_all": ("list", ["mostre todas as imagens", "liste o catálogo"]),
    "group_category": ("group", ["quantas imagens de cada categoria", "quantas imagens por categoria"]),
    "group_origin": ("group", ["quantas imagens de cada origem", "quantas imagens por origem"]),
    "most_recent": ("list", ["qual a imagem mais recente", "imagens mais recentes"]),
}

DATE_PATTERN = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
YEAR_PATTERN = re.compile(r"\b(?:19|20)\d{2}\b")


def _strip_accents(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn")


def _fake_vector(words: list[str]) -> list[float]:
    """Deterministic pseudo-embedding (stands in for the Word2Vec mean vector)."""
    seed = hashlib.sha256(" ".join(words).encode()).digest()
    return [round((seed[i % len(seed)] - 128) / 400, 3) for i in range(EMBEDDING_DIMENSIONS)]


class MockSearchEngine:
    """MOCK: substitui o SearchEngine real até ele ser mergeado. Não usar em produção."""

    def __init__(self, repository: MetadataRepository):
        self.repository = repository

    # ------------------------------------------------------------ NLP (simulated)
    def _preprocess(self, text: str) -> tuple[list[str], list[date]]:
        dates = []
        for day, month, year in DATE_PATTERN.findall(text):
            try:
                dates.append(date(int(year), int(month), int(day)))
            except ValueError:
                pass
        words = re.findall(r"[a-zà-ú]+", text.lower())
        return [w for w in words if w not in STOPWORDS], dates

    def _filters(self, tokens: list[str], text: str, dates: list[date]) -> dict:
        categories, origins = [], []
        for token in tokens:
            if token in CATEGORIES and CATEGORIES[token] not in categories:
                categories.append(CATEGORIES[token])
            if token in ORIGINS and ORIGINS[token] not in origins:
                origins.append(ORIGINS[token])
        years = sorted({d.year for d in dates} | {int(y) for y in YEAR_PATTERN.findall(text)})
        return {"categories": categories, "origins": origins, "dates": dates, "years": years}

    def _choose_intent(self, tokens: list[str], filters: dict) -> str | None:
        words = {_strip_accents(t) for t in tokens}
        has_filter = bool(filters["categories"] or filters["origins"] or filters["dates"] or filters["years"])
        if not words & {"imagem", "imagens", "foto", "fotos", "catalogo", "categoria", "categorias",
                        "origem", "origens", "vegetacao", "agua", "solo", "drone", "satelite"}:
            return None
        if words & {"cada", "categoria", "categorias"} and words & {"quantas", "quantos", "total"}:
            return "group_category"
        if words & {"cada", "origem", "origens"} and words & {"quantas", "quantos", "total"}:
            return "group_origin"
        if words & {"quantas", "quantos", "total", "numero"}:
            return "count_filtered" if has_filter else "count_all"
        if words & {"recente", "recentes", "ultima", "ultimas"}:
            return "most_recent"
        return "list_filtered" if has_filter else "list_all"

    def _references(self, chosen: str | None, tokens: list[str]) -> list[dict]:
        """Simulated cosine scores: the chosen intent first, the others below it."""
        seed = hashlib.sha256(" ".join(tokens).encode()).digest()
        refs = []
        for n, (name, (_, examples)) in enumerate(INTENTS.items()):
            if name == chosen:
                score = 0.86 + seed[0] / 255 * 0.12
            else:
                score = 0.25 + seed[n + 1] / 255 * 0.3
            refs.append({"intent": name, "example": examples[0], "score": round(score, 4)})
        refs.sort(key=lambda r: r["score"], reverse=True)
        if chosen is None:
            for ref in refs:
                ref["score"] = round(ref["score"] * 0.8, 4)  # everything below the threshold
        return refs[:5]

    # ------------------------------------------------------------ SQL (real)
    @staticmethod
    def _where(filters: dict) -> tuple[str, dict]:
        conditions, params = [], {}
        if filters["categories"]:
            conditions.append("category = ANY(%(categories)s)")
            params["categories"] = filters["categories"]
        if filters["origins"]:
            conditions.append("origin = ANY(%(origins)s)")
            params["origins"] = filters["origins"]
        if filters["dates"]:
            conditions.append("date = ANY(%(dates)s)")
            params["dates"] = filters["dates"]
        elif filters["years"]:
            conditions.append("EXTRACT(YEAR FROM date) = ANY(%(years)s)")
            params["years"] = filters["years"]
        return ("WHERE " + " AND ".join(conditions)) if conditions else "", params

    @staticmethod
    def _describe(filters: dict) -> str:
        parts = []
        if filters["categories"]:
            parts.append("de " + " ou ".join(filters["categories"]))
        if filters["origins"]:
            parts.append("obtidas por " + " ou ".join(filters["origins"]))
        if filters["dates"]:
            parts.append("de " + ", ".join(d.strftime("%d/%m/%Y") for d in filters["dates"]))
        elif filters["years"]:
            parts.append("de " + ", ".join(str(y) for y in filters["years"]))
        return (" " + " ".join(parts)) if parts else ""

    def search(self, text: str) -> SearchResponse:
        tokens, dates = self._preprocess(text)
        filters = self._filters(tokens, text, dates)
        intent = self._choose_intent(tokens, filters)
        references = self._references(intent, tokens)

        filter_words = set(CATEGORIES) | set(ORIGINS)
        used = [t for t in tokens if t not in filter_words]
        debug = {
            "mock": True,  # MOCK: o motor real não deve enviar este campo (ou enviar False)
            "tokens": tokens,
            "dates": [d.strftime("%d/%m/%Y") for d in dates],
            "filters": {**filters, "dates": [d.strftime("%d/%m/%Y") for d in filters["dates"]]},
            "embedding": {
                "dimensions": EMBEDDING_DIMENSIONS,
                "preview": _fake_vector(used)[:12] if used else [],
                "words_used": used,
                "words_ignored": [t for t in tokens if t in filter_words],
            },
            "references": references,
            "intent": intent,
            "kind": INTENTS[intent][0] if intent else None,
            "score": references[0]["score"] if references else 0.0,
            "threshold": THRESHOLD,
            "sql": None,
            "params": {},
        }

        if intent is None:
            return SearchResponse(answer="Não entendi, reformule a pergunta.", debug=debug)

        where, params = self._where(filters)
        describe = self._describe(filters)
        debug["params"] = {k: [str(v) for v in vals] for k, vals in params.items()}
        images: list[dict] = []

        if intent == "count_all":
            debug["sql"] = "SELECT count(*) FROM metadata_table"
            answer = f"No total, há {self.repository.count_images()} imagens cadastradas."
        elif intent == "count_filtered":
            debug["sql"] = f"SELECT count(*) FROM metadata_table {where}".strip()
            total = self.repository.count_images(where, params)
            answer = f"Há {total} {'imagem' if total == 1 else 'imagens'}{describe}."
        elif intent in ("group_category", "group_origin"):
            column = "category" if intent == "group_category" else "origin"
            debug["sql"] = f"SELECT {column}, count(*) FROM metadata_table {where} GROUP BY {column}".replace("  ", " ")
            rows = self.repository.count_by(column, where, params)
            label = "categoria" if column == "category" else "origem"
            listed = ", ".join(f"{value}: {total}" for value, total in rows)
            answer = f"Imagens{describe} por {label}: {listed}." if rows else f"Não encontrei imagens{describe}."
        elif intent == "most_recent":
            single = not (set(tokens) & {"imagens", "recentes", "ultimas", "últimas", "fotos"})
            images = self.repository.list_images(where, params)[: 1 if single else 6]
            debug["sql"] = (f"SELECT * FROM metadata_table {where} ORDER BY date DESC "
                            f"LIMIT {1 if single else 6}").replace("  ", " ")
            if not images:
                answer = f"Não encontrei imagens{describe}."
            elif single:
                answer = f"A imagem mais recente{describe} é de {images[0]['date']}."
            else:
                answer = f"Estas são as {len(images)} imagens mais recentes{describe}."
        else:
            debug["sql"] = f"SELECT * FROM metadata_table {where} ORDER BY date DESC".replace("  ", " ")
            images = self.repository.list_images(where, params)
            answer = (f"Encontrei {len(images)} {'imagem' if len(images) == 1 else 'imagens'}{describe}."
                      if images else f"Não encontrei imagens{describe}.")

        return SearchResponse(answer=answer, images=images, debug=debug)
