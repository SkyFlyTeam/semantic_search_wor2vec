import pytest
import spacy
from gensim.models import KeyedVectors

from models import Intent
from services.embedding_service import EmbeddingService
from services.preprocessing_service import PreprocessingService
from services.query_builder import QueryBuilder
from services.response_formatter import ResponseFormatter
from services.search_engine import NOT_UNDERSTOOD, SearchEngine
from services.similarity_service import SimilarityService
from services.slot_extractor_service import SlotExtractorService

# Tiny hand-made "Word2Vec": counting words point one way, listing words another.
VECTORS = {
    "quantas": [1.0, 0.0, 0.0],
    "imagens": [0.5, 0.5, 0.0],
    "existem": [1.0, 0.1, 0.0],
    "mostre": [0.0, 1.0, 0.0],
    "liste": [0.1, 1.0, 0.0],
    "capital": [0.0, 0.0, 1.0],
    "água": [0.3, 0.3, 0.3],
}

INTENTS = [
    Intent(1, "count_images", ["quantas imagens"], "SELECT count(*) FROM metadata_table {where}", "count"),
    Intent(2, "list_images", ["mostre imagens"],
           "SELECT id, category, date, origin, path FROM metadata_table {where} ORDER BY date DESC", "list"),
]


class IdentityTypoCorrector:
    def execute(self, input):
        return input


class FakeRepository:
    def __init__(self, rows):
        self.rows = rows
        self.calls = []

    def get_intents(self):
        return INTENTS

    def run(self, sql, params=None):
        self.calls.append((sql, params))
        return self.rows


def make_engine(rows=((3,),)):
    vec_model = KeyedVectors(vector_size=3)
    vec_model.add_vectors(list(VECTORS), list(VECTORS.values()))
    repository = FakeRepository(list(rows))
    engine = SearchEngine(
        preprocessor=PreprocessingService(spacy.blank("pt"), {"de", "a", "da", "qual"}, IdentityTypoCorrector()),
        slot_extractor=SlotExtractorService(),
        embedder=EmbeddingService(vec_model, ignored_words={"água", "drone"}),
        similarity=SimilarityService(threshold=0.9),
        query_builder=QueryBuilder(),
        repository=repository,
        formatter=ResponseFormatter(),
    )
    engine.build_references()
    return engine, repository


def test_build_references_embeds_every_example():
    engine, _ = make_engine()
    assert engine.reference_examples == ["quantas imagens", "mostre imagens"]
    assert [intent.name for intent, _ in engine.similarity.references] == ["count_images", "list_images"]


def test_search_runs_the_sql_of_the_most_similar_intent_with_the_filters():
    engine, repository = make_engine(rows=[(3,)])
    response = engine.search("Quantas imagens de água existem?")

    assert response.answer == "Há 3 imagens de água."
    assert repository.calls == [
        ("SELECT count(*) FROM metadata_table WHERE category = ANY(%(categories)s)", {"categories": ["água"]}),
    ]
    debug = response.debug
    assert debug["intent"] == "count_images"
    assert debug["kind"] == "count"
    assert debug["score"] >= debug["threshold"] == 0.9
    assert debug["references"][0]["example"] == "quantas imagens"
    assert debug["embedding"]["words_used"] == ["quantas", "imagens", "existem"]
    assert debug["embedding"]["words_ignored"] == ["água"]
    assert debug["params"] == {"categories": ["água"]}
    assert "mock" not in debug


def test_search_below_the_threshold_runs_no_sql():
    engine, repository = make_engine()
    response = engine.search("Qual a capital da França?")

    assert response.answer == NOT_UNDERSTOOD
    assert response.debug["intent"] is None
    assert response.debug["score"] < 0.9
    assert repository.calls == []


def test_search_with_no_known_word_runs_no_sql():
    engine, repository = make_engine()
    response = engine.search("xyz abc")

    assert response.answer == NOT_UNDERSTOOD
    assert response.debug["embedding"]["preview"] == []
    assert response.debug["references"] == []
    assert repository.calls == []


@pytest.mark.parametrize("text, intent", [("liste as imagens", "list_images"), ("quantas existem", "count_images")])
def test_search_picks_the_closest_intent(text, intent):
    engine, _ = make_engine(rows=[])
    assert engine.search(text).debug["intent"] == intent
