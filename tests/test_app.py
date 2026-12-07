import os
from unittest.mock import patch

import pytest

from models import SearchResponse

os.environ.setdefault("DATABASE_URL", "postgresql://test:test@localhost:1/test")

# app.py runs the initialization pipeline (Word2Vec + database) on import: skip it here
with patch("bootstrap.initialize"):
    import app as web  # noqa: E402

IMAGES = [
    {"id": 1, "category": "vegetação", "date": "09/07/2021", "origin": "satélite",
     "path": "vegetacao_satelite_01.jpg", "url": "/images/1"},
    {"id": 2, "category": "água", "date": "15/04/2022", "origin": "drone",
     "path": "agua_drone_01.jpg", "url": "/images/2"},
]


class FakeRepository:
    """Stands in for MetadataRepository: no database needed."""

    def list_images(self):
        return IMAGES

    def get_image_path(self, image_id):
        return next((i["path"] for i in IMAGES if i["id"] == image_id), None)


class FakeEngine:
    """Stands in for SearchEngine: records the query and returns a fixed response."""

    def __init__(self):
        self.queries = []

    def search(self, text):
        self.queries.append(text)
        return SearchResponse(answer="Há 2 imagens.", images=IMAGES[:1], debug={"intent": "count_images"})


@pytest.fixture
def engine():
    return FakeEngine()


@pytest.fixture
def client(monkeypatch, tmp_path, engine):
    (tmp_path / "vegetacao_satelite_01.jpg").write_bytes(b"\xff\xd8\xff fake jpeg")
    monkeypatch.setattr(web, "repository", FakeRepository())
    monkeypatch.setattr(web, "engine", engine)
    monkeypatch.setattr(web, "IMAGE_DIR", str(tmp_path))
    web.app.config["TESTING"] = True
    return web.app.test_client()


def test_index_serves_the_single_page(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b'id="pergunta"' in response.data
    assert b"js/app.js" in response.data


@pytest.mark.parametrize("payload", [{}, {"query": ""}, {"query": "   "}, {"query": "x" * 301}])
def test_search_rejects_invalid_queries(client, engine, payload):
    response = client.post("/api/search", json=payload)
    assert response.status_code == 400
    assert "error" in response.get_json()
    assert engine.queries == []


def test_search_returns_the_uml_response(client, engine):
    response = client.post("/api/search", json={"query": "  Quantas imagens?  "})
    assert response.status_code == 200
    assert response.get_json() == {
        "answer": "Há 2 imagens.",
        "images": IMAGES[:1],
        "debug": {"intent": "count_images"},
    }
    assert engine.queries == ["Quantas imagens?"]


def test_catalog_lists_all_images(client):
    response = client.get("/api/images")
    assert response.status_code == 200
    assert len(response.get_json()) == 2


def test_image_file_is_served(client):
    response = client.get("/images/1")
    assert response.status_code == 200
    assert response.data.startswith(b"\xff\xd8\xff")


def test_unknown_image_returns_404(client):
    assert client.get("/images/999").status_code == 404
