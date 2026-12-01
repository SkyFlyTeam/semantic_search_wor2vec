import re
from datetime import date

import spacy

from models import ProcessedQuery
from services.service import Service
from services.typo_corrector_service import TypoCorrectorService

DATE_PATTERN = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")


class PreprocessingService(Service[str, ProcessedQuery]):
    def __init__(
        self,
        nlp: spacy.Language,
        stopwords: set[str],
        typo_corrector: TypoCorrectorService,
    ):
        self.nlp = nlp
        self.stopwords = stopwords
        self.typo_corrector = typo_corrector

    def _extract_dates(self, text: str) -> list[date]:
        dates = []
        for day, month, year in DATE_PATTERN.findall(text):
            dates.append(date(int(year), int(month), int(day)))
        return dates

    def execute(self, input: str) -> ProcessedQuery:
        dates = self._extract_dates(input)

        doc = self.nlp(input.lower())
        tokens = [
            token.text
            for token in doc
            if token.is_alpha and token.text not in self.stopwords
        ]
        tokens = self.typo_corrector.execute(tokens)

        return ProcessedQuery(raw_text=input, tokens=tokens, dates=dates)
