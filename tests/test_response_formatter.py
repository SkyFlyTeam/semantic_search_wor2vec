from datetime import date

import pytest

from models import Filters, Intent
from services.response_formatter import ResponseFormatter


def make_intent(name, kind):
    return Intent(id=1, name=name, examples=[], query="", kind=kind)


ROW = (7, "água", date(2025, 4, 21), "drone", "agua_drone_01.jpg")


@pytest.fixture
def formatter():
    return ResponseFormatter()


def test_count_without_filters(formatter):
    response = formatter.format(make_intent("count_images", "count"), [(57,)], Filters())
    assert response.answer == "No total, há 57 imagens cadastradas."
    assert response.images == []


def test_count_with_filters(formatter):
    filters = Filters(categories=["água"], origins=["drone"])
    response = formatter.format(make_intent("count_images", "count"), [(1,)], filters)
    assert response.answer == "Há 1 imagem de água obtidas por drone."


def test_group_lists_each_value(formatter):
    rows = [("satélite", 30), ("drone", 27)]
    response = formatter.format(make_intent("group_by_origin", "group"), rows, Filters())
    assert response.answer == "Imagens por origem: satélite: 30, drone: 27."


def test_list_returns_the_images(formatter):
    response = formatter.format(make_intent("list_images", "list"), [ROW], Filters(years=[2025]))
    assert response.answer == "Encontrei 1 imagem de 2025."
    assert response.images == [{
        "id": 7, "category": "água", "date": "21/04/2025", "origin": "drone",
        "path": "agua_drone_01.jpg", "url": "/images/7",
    }]


def test_most_recent(formatter):
    response = formatter.format(make_intent("most_recent", "list"), [ROW], Filters())
    assert response.answer == "A imagem mais recente é de 21/04/2025."


@pytest.mark.parametrize("kind", ["list", "group"])
def test_no_rows(formatter, kind):
    response = formatter.format(make_intent("x", kind), [], Filters(categories=["vegetação"]))
    assert response.answer == "Não encontrei imagens de vegetação."
