import os

import pytest

os.environ.setdefault("DATABASE_URL", "postgresql://test:test@localhost:1/test")

import app as web  # noqa: E402
from services.mock_search_engine import MockSearchEngine  # noqa: E402

IMAGES = [
    {"id": 1, "category": "vegetação", "date": "09/07/2021", "origin": "satélite",
     "path": "vegetacao_satelite_01.jpg", "url": "/images/1"},
    {"id": 2, "category": "água", "date": "15/04/2022", "origin": "drone",
     "path": "agua_drone_01.jpg", "url": "/images/2"},
]


class FakeRepository:
    """Stands in for MetadataRepository: no database needed."""

    def list_images(self, where="", params=None, order=""):
        params = params or {}
        images = IMAGES
        if "categories" in params:
            images = [i for i in images if i["category"] in params["categories"]]
        if "origins" in params:
            images = [i for i in images if i["origin"] in params["origins"]]
        return images

    def count_images(self, where="", params=None):
        return len(self.list_images(where, params))

    def count_by(self, column, where="", params=None):
        key = "category" if column == "category" else "origin"
        totals = {}
        for image in self.list_images(where, params):
            totals[image[key]] = totals.get(image[key], 0) + 1
        return sorted(totals.items())

    def get_image_path(self, image_id):
        return next((i["path"] for i in IMAGES if i["id"] == image_id), None)


@pytest.fixture
def client(monkeypatch, tmp_path):
    repository = FakeRepository()
    (tmp_path / "vegetacao_satelite_01.jpg").write_bytes(b"\xff\xd8\xff fake jpeg")
    monkeypatch.setattr(web, "repository", repository)
    monkeypatch.setattr(web, "engine", MockSearchEngine(repository))
    monkeypatch.setattr(web, "IMAGE_DIR", str(tmp_path))
    web.app.config["TESTING"] = True
    return web.app.test_client()


def search(client, query):
    return client.post("/api/search", json={"query": query})


def test_index_serves_the_single_page(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b'id="pergunta"' in response.data
    assert b"js/app.js" in response.data


@pytest.mark.parametrize("payload", [{}, {"query": ""}, {"query": "   "}, {"query": "x" * 301}])
def test_search_rejects_invalid_queries(client, payload):
    response = client.post("/api/search", json=payload)
    assert response.status_code == 400
    assert "error" in response.get_json()


def test_search_returns_the_uml_response(client):
    data = search(client, "Quantas imagens estão catalogadas?").get_json()
    assert set(data) == {"answer", "images", "debug"}
    assert data["answer"] == "No total, há 2 imagens cadastradas."
    assert data["debug"]["mock"] is True
    assert data["debug"]["intent"] == "count_all"


def test_search_lists_filtered_images(client):
    data = search(client, "Quais imagens possuem vegetação?").get_json()
    assert [i["id"] for i in data["images"]] == [1]
    assert data["debug"]["filters"]["categories"] == ["vegetação"]


def test_search_out_of_domain_question(client):
    data = search(client, "Qual a capital da França?").get_json()
    assert data["debug"]["intent"] is None
    assert data["images"] == []
    assert "Não entendi" in data["answer"]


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
