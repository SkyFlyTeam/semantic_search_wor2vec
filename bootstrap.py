"""
Initialization pipeline (runs once, when the app starts).

Steps (see the "Inicialização" lane of docs/semantic_search_uml.drawio):
    1. Load the pre-trained Word2Vec model (gensim).      <- implemented here
    2. Load the intents and example sentences (PostgreSQL).
    3. Preprocess each example (same pipeline as the query).
    4. Build the embedding of each reference sentence.
    5. Keep the reference embeddings in memory.
"""

import logging
import os
import time
from pathlib import Path

from gensim.models import KeyedVectors

DEFAULT_W2V_PATH = "models/w2v.kv"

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


def initialize() -> KeyedVectors:
    """
    Runs the initialization pipeline and logs how long each step takes.
    For now only step 1 (loading the model) is implemented.
    """
    start = time.perf_counter()
    vec_model = load_vec_model()
    elapsed = time.perf_counter() - start

    logger.info(
        "Word2Vec model loaded in %.2fs (%d words, %d dimensions)",
        elapsed,
        len(vec_model),
        vec_model.vector_size,
    )
    return vec_model
