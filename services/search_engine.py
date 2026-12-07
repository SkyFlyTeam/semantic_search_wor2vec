"""
SearchEngine of the UML: connects the services of the flowchart.

    text -> PreprocessingService -> SlotExtractorService (filters)
         -> EmbeddingService (sentence vector) -> SimilarityService (best intent)
         -> QueryBuilder (parameterized SQL) -> MetadataRepository (PostgreSQL)
         -> ResponseFormatter -> SearchResponse(answer, images, debug)
"""

import logging

from models import SearchResponse
from services.embedding_service import EmbeddingService
from services.metadata_repository import MetadataRepository
from services.preprocessing_service import PreprocessingService
from services.query_builder import QueryBuilder
from services.response_formatter import ResponseFormatter
from services.similarity_service import SimilarityService
from services.slot_extractor_service import SlotExtractorService

NOT_UNDERSTOOD = "Não entendi, reformule a pergunta."
DEBUG_REFERENCES = 5      # how many reference sentences the debug panel shows
DEBUG_VECTOR_PREVIEW = 12  # how many embedding values the debug panel shows

logger = logging.getLogger(__name__)


class SearchEngine:
    def __init__(
        self,
        preprocessor: PreprocessingService,
        slot_extractor: SlotExtractorService,
        embedder: EmbeddingService,
        similarity: SimilarityService,
        query_builder: QueryBuilder,
        repository: MetadataRepository,
        formatter: ResponseFormatter,
    ):
        self.preprocessor = preprocessor
        self.slot_extractor = slot_extractor
        self.embedder = embedder
        self.similarity = similarity
        self.query_builder = query_builder
        self.repository = repository
        self.formatter = formatter
        # example sentence of each reference, aligned with similarity.references
        self.reference_examples: list[str] = []

    def build_references(self) -> None:
        """
        Initialization steps 2-5: load the intents, preprocess and embed each
        example sentence, and keep the vectors in memory (SimilarityService).
        """
        for intent in self.repository.get_intents():
            for example in intent.examples:
                vec = self.embedder.execute(self.preprocessor.execute(example).tokens)
                if vec is None:
                    logger.warning("Example '%s' of intent '%s' has no word in the vocabulary", example, intent.name)
                    continue
                self.similarity.add_reference(intent, vec)
                self.reference_examples.append(example)

    def search(self, text: str) -> SearchResponse:
        query = self.preprocessor.execute(text)
        filters = self.slot_extractor.execute(query)
        vec = self.embedder.execute(query.tokens)

        ignored = self.embedder.ignored_words
        vocabulary = self.embedder.vec_model
        debug = {
            "tokens": query.tokens,
            "dates": [d.strftime("%d/%m/%Y") for d in query.dates],
            "filters": {
                "categories": filters.categories,
                "origins": filters.origins,
                "dates": [d.strftime("%d/%m/%Y") for d in filters.dates],
                "years": filters.years,
            },
            "embedding": {
                "dimensions": vocabulary.vector_size,
                "preview": [round(v, 4) for v in vec[:DEBUG_VECTOR_PREVIEW]] if vec else [],
                "words_used": [t for t in query.tokens if t not in ignored and t in vocabulary],
                "words_ignored": [t for t in query.tokens if t in ignored or t not in vocabulary],
            },
            "references": [],
            "intent": None,
            "kind": None,
            "score": 0.0,
            "threshold": self.similarity.threshold,
            "sql": None,
            "params": {},
        }

        if vec is None:
            return SearchResponse(answer=NOT_UNDERSTOOD, debug=debug)

        ranked = sorted(
            zip(self.similarity.references, self.reference_examples, self.similarity.scores(vec)),
            key=lambda item: item[2],
            reverse=True,
        )
        debug["references"] = [
            {"intent": intent.name, "example": example, "score": round(score, 4)}
            for (intent, _), example, score in ranked[:DEBUG_REFERENCES]
        ]

        match = self.similarity.execute(vec)
        debug["score"] = round(match.score, 4)
        if match.intent is None:
            return SearchResponse(answer=NOT_UNDERSTOOD, debug=debug)

        sql, params = self.query_builder.build(match.intent, filters)
        rows = self.repository.run(sql, params)
        response = self.formatter.format(match.intent, rows, filters)

        debug.update(
            intent=match.intent.name,
            kind=match.intent.kind,
            sql=sql,
            params={key: [str(v) for v in values] for key, values in params.items()},
        )
        response.debug = debug
        return response
