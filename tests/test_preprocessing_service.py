from datetime import date

import pytest
import spacy

from models import ProcessedQuery
from services.preprocessing_service import PreprocessingService


class _IdentityTypoCorrector:
    def execute(self, input: list[str]) -> list[str]:
        return input


class _RecordingTypoCorrector:
    def __init__(self):
        self.received: list[str] | None = None

    def execute(self, input: list[str]) -> list[str]:
        self.received = input
        return [token.upper() for token in input]


@pytest.fixture(scope="module")
def nlp():
    return spacy.blank("pt")


@pytest.fixture
def stopwords():
    return {"o", "a", "de", "do", "e", "eu"}


@pytest.fixture
def service(nlp, stopwords):
    return PreprocessingService(nlp, stopwords, _IdentityTypoCorrector())


def test_execute_returns_processed_query(service):
    result = service.execute("Eu queria tomar água!")

    assert isinstance(result, ProcessedQuery)
    assert result.raw_text == "Eu queria tomar água!"


def test_execute_lowercases_and_tokenizes(service):
    result = service.execute("Eu Queria Tomar Água!")

    assert result.tokens == ["queria", "tomar", "água"]


def test_execute_removes_stopwords(service):
    result = service.execute("Eu quero a água do poço")

    assert result.tokens == ["quero", "água", "poço"]


def test_execute_drops_punctuation_and_numbers(service):
    result = service.execute("Há 2 imagens, certo?")

    assert result.tokens == ["há", "imagens", "certo"]


def test_execute_extracts_dates_without_leaking_into_tokens(service):
    result = service.execute("imagens de 05/03/2024 e 12/11/2023")

    assert result.dates == [date(2024, 3, 5), date(2023, 11, 12)]
    assert result.tokens == ["imagens"]


def test_execute_with_no_dates_returns_empty_list(service):
    result = service.execute("quantas imagens existem")

    assert result.dates == []


def test_execute_delegates_token_correction_to_typo_corrector(nlp, stopwords):
    corrector = _RecordingTypoCorrector()
    service = PreprocessingService(nlp, stopwords, corrector)

    result = service.execute("imagem vegetacao")

    assert corrector.received == ["imagem", "vegetacao"]
    assert result.tokens == ["IMAGEM", "VEGETACAO"]
