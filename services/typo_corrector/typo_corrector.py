import json
import unicodedata
from pathlib import Path
from spellchecker import SpellChecker

from services.service import Service

ABBREVIATIONS_PATH = Path(__file__).parent / "abbreviations.json"
DOMAIN_TERMS_PATH = Path(__file__).parent / "domain_terms.json"

def strip_accents(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text)  
    return "".join(char for char in decomposed if unicodedata.category(char) != "Mn")


class TypoCorrector(Service[list[str], list[str]]):

    def __init__(self, language='pt', distance=2,
                 abbreviations_path=ABBREVIATIONS_PATH, domain_terms_path=DOMAIN_TERMS_PATH):
        self.spell = SpellChecker(language=language, distance=distance)
        self.abbreviations = self._load_abbreviations(abbreviations_path)
        self.domain_terms = self._load_domain_terms(domain_terms_path)

    def _load_abbreviations(self, path: Path) -> dict[str, str]:
        """Load abbreviations from a JSON file and return a dictionary mapping abbreviations to their expansions."""

        with open(path, encoding="utf-8") as f:
            abbreviations = {k.lower(): v for k, v in json.load(f).items()}

        # Words produced by expansions are trusted, so the spellchecker must know them
        self.spell.word_frequency.load_words(
            word for expansion in abbreviations.values() for word in expansion.split()
        )
        
        return abbreviations

    def _load_domain_terms(self, path: Path) -> set[str]:
        """Load domain-specific terms from a JSON file and return a set of them."""

        with open(path, encoding="utf-8") as f:
            domain_terms = {term.lower() for term in json.load(f)}

        # Users often type without accents, and the spellchecker always prefers a 1-edit candidate over a 2-edit one
        # ("catalgo" -> "cavalgo" beats "catálogo"). So the unaccented form is boosted too, then mapped back to the accented one
        self.unaccented_domain_terms = {
            strip_accents(term): term for term in domain_terms if strip_accents(term) != term
        }

        # Give every domain term the frequency of the most common word in the dictionary,
        # so a misspelled term ("drome") is corrected to it ("drone") instead of to a more common word ("dorme")
        word_frequency = self.spell.word_frequency
        boost = max(word_frequency.dictionary.values()) # Get the frequency of the most common word in the dictionary
        boosted = domain_terms | self.unaccented_domain_terms.keys() # Get the set of all domain terms and their unaccented forms
        word_frequency.load_json({term: boost - word_frequency[term] for term in boosted})  # Boost the frequency of each domain term and its unaccented form
        return domain_terms

    def _expand_abbreviations(self, tokens: list[str]) -> list[str]:
        expanded = []
        for token in tokens:
            expansion = self.abbreviations.get(token.lower())
            if expansion is None: # If the token is not an abbreviation, keep it as is
                expanded.append(token)
            else:
                expanded.extend(expansion.split())  # Get the actual words from the abbreviation and multi-word expansions ("fds" -> "fim de semana") become several tokens
        return expanded

    def execute(self, tokens: list[str]) -> list[str]:
        tokens = self._expand_abbreviations(tokens)
        unknown = self.spell.unknown(tokens)  # Check for unknown or misspelled words and returns a set of them
        cache = {}                            # Remember corrections for repeated words
        corrected_tokens = []

        for token in tokens:
            if token.lower() in unknown: 
                if token not in cache: # Hasn't been corrected yet
                    suggestion = self.spell.correction(token) # Get the most likely correction for the misspelled word
                    cache[token] = suggestion if suggestion is not None else token # If no suggestion is found, keep the original token
                corrected_tokens.append(cache[token])
            else:
                corrected_tokens.append(token)

        # Restore accents on domain terms ("catalogo" -> "catálogo"), whether typed that way or produced by the correction
        return [self.unaccented_domain_terms.get(token.lower(), token) for token in corrected_tokens]




def teste():
    typo_corrector = TypoCorrector()
    tokens = ["qnts", "imgs","de", "agua", "foram", "tiradas", "por", "vant", "em", "jan", "no", "fds"]
    corrected_tokens = typo_corrector.execute(tokens)
    print(corrected_tokens)

if __name__ == "__main__":
    teste()