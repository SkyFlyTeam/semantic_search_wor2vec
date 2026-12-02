import pytest

from services.typo_corrector import TypoCorrectorService


@pytest.fixture(scope="module")
def corrector():
    # Loading the Portuguese dictionary is slow, so one instance is shared by every test in this file
    return TypoCorrectorService()


def test_execute_corrects_full_query(corrector):
    tokens = ["qnts", "imgs", "de", "agua", "foram", "tiradas", "por", "vant", "em", "jan", "no", "fds"]

    assert corrector.execute(tokens) == [
        "quantos", "imagens", "de", "água", "foram", "tiradas", "por", "drone", "em", "janeiro", "no", "fim", "de", "semana",
    ]


@pytest.mark.parametrize("abbreviation, expected", [
    ("vc", ["você"]),
    ("pq", ["porque"]),
    ("img", ["imagem"]),
    ("sat", ["satélite"]),
    ("fds", ["fim", "de", "semana"]),  # Multi-word expansion becomes several tokens
])
def test_execute_expands_abbreviations(corrector, abbreviation, expected):
    assert corrector.execute([abbreviation]) == expected


def test_execute_expands_abbreviations_case_insensitively(corrector):
    assert corrector.execute(["VC"]) == ["você"]


@pytest.mark.parametrize("typo, expected", [
    ("drome", "drone"),          # Would be "dorme" without the domain boost
    ("catalgo", "catálogo"),     # Would be "cavalgo" without boosting the unaccented form
    ("imajem", "imagem"),
    ("vejetacao", "vegetação"),
    ("satelte", "satélite"),
    ("categria", "categoria"),
    ("aerio", "aéreo"),
])
def test_execute_prefers_domain_terms_when_correcting(corrector, typo, expected):
    assert corrector.execute([typo]) == [expected]


@pytest.mark.parametrize("unaccented, expected", [
    ("catalogo", "catálogo"),
    ("satelites", "satélites"),
    ("vegetacao", "vegetação"),
])
def test_execute_restores_accents_on_domain_terms(corrector, unaccented, expected):
    assert corrector.execute([unaccented]) == [expected]


@pytest.mark.parametrize("word", ["dorme", "casa", "dia", "cavalgo", "existem"])
def test_execute_keeps_known_words(corrector, word):
    assert corrector.execute([word]) == [word]


def test_execute_returns_empty_list_for_empty_input(corrector):
    assert corrector.execute([]) == []
