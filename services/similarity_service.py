from math import sqrt

from models import Intent, MatchResult
from services.service import Service


class SimilarityService(Service[list[float], MatchResult]):
    def __init__(self, threshold: float):
        self.threshold = threshold
        self.references: list[tuple[Intent, list[float]]] = []

    def add_reference(self, intent: Intent, vec: list[float]) -> None:
        self.references.append((intent, vec))

    def _cosine(self, a: list[float], b: list[float]) -> float:
        """
        cos(a, b) = Σ aᵢ·bᵢ / (√Σ aᵢ² · √Σ bᵢ²).
        """
        if len(a) != len(b):
            raise ValueError(f"Vectors must have the same size ({len(a)} != {len(b)})")

        dot = sum(x * y for x, y in zip(a, b))
        norm_a = sqrt(sum(x * x for x in a))
        norm_b = sqrt(sum(y * y for y in b))

        if norm_a == 0 or norm_b == 0:  # zero vector: no direction to compare
            return 0.0

        return dot / (norm_a * norm_b)

    def scores(self, input: list[float]) -> list[float]:
        """Cosine of the query vector with each reference, in the order they were added."""
        return [self._cosine(input, ref_vec) for _, ref_vec in self.references]

    def execute(self, input: list[float]) -> MatchResult:
        """
        Returns the reference intent most similar to the query vector.
        If the best score is below the threshold, intent is None.
        """
        best_intent: Intent | None = None
        best_score = 0.0

        for (intent, _), score in zip(self.references, self.scores(input)):
            if best_intent is None or score > best_score:
                best_intent, best_score = intent, score

        if best_score < self.threshold:
            return MatchResult(intent=None, score=best_score)

        return MatchResult(intent=best_intent, score=best_score)
