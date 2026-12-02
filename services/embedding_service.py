from gensim.models import KeyedVectors

from services.service import Service


class EmbeddingService(Service[list[str], "list[float] | None"]):
    def __init__(self, vec_model: KeyedVectors, ignored_words: set[str] | None = None):
        self.vec_model = vec_model
        self.ignored_words = ignored_words or set()

    def _mean(self, vecs: list[list[float]]) -> list[float]:
        """
        Element-wise mean of the word vectors: result[i] = Σ vec[i] / n.
        """
        n = len(vecs)
        total = [0.0] * len(vecs[0])
        for vec in vecs:
            for i, value in enumerate(vec):
                total[i] += float(value)
        return [value / n for value in total]

    def execute(self, input: list[str]) -> list[float] | None:
        """
        Sentence embedding = mean of the vectors of its words.
        Skips ignored (filter) words and words outside the model's vocabulary.
        Returns None when no word is left to embed.
        """
        vecs = [
            self.vec_model[token]
            for token in input
            if token not in self.ignored_words and token in self.vec_model
        ]

        if not vecs:
            return None

        return self._mean(vecs)
