import re

from models import Filters, ProcessedQuery
from services.service import Service

DEFAULT_CATEGORIES = {
    "vegetação": "vegetação",
    "vegetações": "vegetação",
    "água": "água",
    "águas": "água",
    "solo": "solo exposto",
    "solos": "solo exposto",
    "solo exposto": "solo exposto",
    "solos expostos": "solo exposto",
}

DEFAULT_ORIGINS = {
    "satélite": "satélite",
    "satélites": "satélite",
    "drone": "drone",
    "drones": "drone",
    "aéreo": "aéreo",
    "aérea": "aéreo",
    "aéreos": "aéreo",
    "aéreas": "aéreo",
}

YEAR_PATTERN = re.compile(r"\b(?:19|20)\d{2}\b")


class SlotExtractorService(Service[ProcessedQuery, Filters]):
    def __init__(
        self,
        categories: dict[str, str] | None = None,
        origins: dict[str, str] | None = None,
    ):
        self.categories = self._normalize(categories) if categories is not None else dict(DEFAULT_CATEGORIES)
        self.origins = self._normalize(origins) if origins is not None else dict(DEFAULT_ORIGINS)

    @staticmethod
    def _normalize(terms: dict[str, str]) -> dict[str, str]:
        return {term.lower(): value for term, value in terms.items()}

    @staticmethod
    def _match_terms(tokens: list[str], vocabulary: dict[str, str]) -> list[str]:
        """
        Matches the longest n-gram found in ``vocabulary`` at each position.
        Example: ["solo", "exposto"] matches "solo exposto" before "solo".
        """
        if not tokens or not vocabulary:
            return []

        max_words = max(len(term.split()) for term in vocabulary)
        matches: list[str] = []
        index = 0

        while index < len(tokens):
            for size in range(min(max_words, len(tokens) - index), 0, -1):
                phrase = " ".join(tokens[index:index + size])
                canonical = vocabulary.get(phrase)
                if canonical is not None:
                    if canonical not in matches:
                        matches.append(canonical)
                    index += size
                    break
            else:
                index += 1

        return matches

    @staticmethod
    def _extract_years(query: ProcessedQuery) -> list[int]:
        years: list[int] = []

        for value in query.dates:
            if value.year not in years:
                years.append(value.year)

        for raw_year in YEAR_PATTERN.findall(query.raw_text):
            year = int(raw_year)
            if year not in years:
                years.append(year)

        return years

    def execute(self, query: ProcessedQuery) -> Filters:
        tokens = [token.lower() for token in query.tokens]

        return Filters(
            categories=self._match_terms(tokens, self.categories),
            origins=self._match_terms(tokens, self.origins),
            dates=list(query.dates),
            years=self._extract_years(query),
        )
