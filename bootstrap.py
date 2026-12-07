"""
Initialization pipeline (runs once, when the app starts).

Steps (see the "Inicialização" lane of docs/semantic_search_uml.drawio):
    1. Load the pre-trained Word2Vec model (gensim).
    2. Load the intents and example sentences (PostgreSQL).
    3. Preprocess each example (same pipeline as the query).
    4. Build the embedding of each reference sentence.
    5. Keep the reference embeddings in memory.

Steps 2-5 are SearchEngine.build_references().
"""

import logging
import os
import time
from pathlib import Path

import spacy
from gensim.models import KeyedVectors
from nltk.corpus import stopwords

from services.embedding_service import EmbeddingService
from services.metadata_repository import MetadataRepository
from services.preprocessing_service import PreprocessingService
from services.query_builder import QueryBuilder
from services.response_formatter import ResponseFormatter
from services.search_engine import SearchEngine
from services.similarity_service import SimilarityService
from services.slot_extractor_service import SlotExtractorService
from services.typo_corrector import TypoCorrectorService

DEFAULT_W2V_PATH = "models/w2v.kv"
DEFAULT_THRESHOLD = 0.75

# NLTK stopwords that tell the intents apart ("qual a MAIS recente", "POR categoria")
KEPT_STOPWORDS = {"qual", "mais", "por"}

logger = logging.getLogger(__name__)


def load_vec_model(path: str | os.PathLike | None = None) -> KeyedVectors:
    """
    Loads the Word2Vec vectors saved in gensim's native format (KeyedVectors.save).

    The path comes from the argument, then the W2V_PATH environment variable,
    then models/w2v.kv. The vectors are memory-mapped read-only, so the
    gunicorn workers share the same pages instead of each loading a copy.
    """
    path = Path(path or os.environ.get("W2V_PATH", DEFAULT_W2V_PATH))

    if not path.is_file():
        raise FileNotFoundError(
            f"Word2Vec model not found at '{path}'. Download a pre-trained Portuguese "
            "model, convert it to gensim's format and save it there (see README)."
        )

    return KeyedVectors.load(str(path), mmap="r")


def build_engine(vec_model: KeyedVectors, repository: MetadataRepository, threshold: float) -> SearchEngine:
    """Wires the services of the UML into a SearchEngine (references not built yet)."""
    preprocessor = PreprocessingService(
        nlp=spacy.blank("pt"),
        stopwords=set(stopwords.words("portuguese")) - KEPT_STOPWORDS,
        typo_corrector=TypoCorrectorService(),
    )
    slot_extractor = SlotExtractorService()

    # Filter words go to the WHERE clause, not to the embedding ("solo exposto" -> "solo", "exposto")
    filter_terms = slot_extractor.categories.keys() | slot_extractor.origins.keys()
    filter_words = {word for term in filter_terms for word in term.split()}

    return SearchEngine(
        preprocessor=preprocessor,
        slot_extractor=slot_extractor,
        embedder=EmbeddingService(vec_model, ignored_words=filter_words),
        similarity=SimilarityService(threshold),
        query_builder=QueryBuilder(),
        repository=repository,
        formatter=ResponseFormatter(),
    )


def initialize(repository: MetadataRepository) -> SearchEngine:
    """Runs the initialization pipeline and logs how long each part takes."""
    start = time.perf_counter()
    vec_model = load_vec_model()
    logger.info(
        "Word2Vec model loaded in %.2fs (%d words, %d dimensions)",
        time.perf_counter() - start,
        len(vec_model),
        vec_model.vector_size,
    )

    start = time.perf_counter()
    threshold = float(os.environ.get("SIMILARITY_THRESHOLD", DEFAULT_THRESHOLD))
    engine = build_engine(vec_model, repository, threshold)
    engine.build_references()
    if not engine.reference_examples:
        logger.warning(
            "No intent examples found in the database: every question will be answered with "
            "'Não entendi'. If the volume predates db/init/03_intents.sql, reset it (docker compose down -v)."
        )
    logger.info(
        "Search engine ready in %.2fs (%d reference sentences, threshold %.2f)",
        time.perf_counter() - start,
        len(engine.reference_examples),
        threshold,
    )
    return engine
