"""
Web controller (Flask) of the semantic search engine — the «controller» app of the UML.

Routes:
    GET  /                 single page (templates/index.html)
    POST /api/search       {"query": "..."} -> SearchResponse {answer, images, debug}
    GET  /api/images       whole catalog (metadata_table), used by the home page
    GET  /images/<id>      image file of one catalog record
    GET  /health           database health check
"""

import logging
import os
from dataclasses import asdict

import psycopg
from flask import Flask, abort, jsonify, render_template, request, send_from_directory

from services.metadata_repository import MetadataRepository
from services.mock_search_engine import MockSearchEngine  # MOCK: trocar pelo SearchEngine real (ver abaixo)

from bootstrap import initialize

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

DATABASE_URL = os.environ["DATABASE_URL"]
IMAGE_DIR = os.path.abspath(os.environ.get("IMAGE_DIR", "images"))
MAX_QUERY_LENGTH = 300

EXAMPLES = [
    "Quantas imagens estão catalogadas?",
    "Há quantas imagens?",
    "Quais imagens possuem vegetação?",
    "Mostre imagens de água por satélite",
    "Quantas imagens de solo exposto existem?",
    "Imagens de drone de 2025",
    "Qual a imagem mais recente?",
    "Quantas imagens de cada categoria?",
    "Qual a capital da França?",
]

app = Flask(__name__)
app.json.ensure_ascii = False

repository = MetadataRepository(DATABASE_URL)

# ============================================================================
# ⚠️  MOCK — MOTOR DE BUSCA SIMULADO (TEMPORÁRIO)
# ----------------------------------------------------------------------------
# TODO(trocar para o real): quando o SearchEngine (Word2Vec + cosseno) for
# mergeado, substituir a linha abaixo por algo como:
#
#     from services.search_engine import SearchEngine
#     engine = SearchEngine(...)        # pré-processamento, filtros, embedding,
#                                       # similaridade, QueryBuilder, repository
#
# O motor real precisa manter a mesma interface:
#     engine.search(text: str) -> SearchResponse(answer, images, debug)
# e, quando for real, NÃO enviar debug["mock"] = True (a faixa amarela de
# "dados simulados" na página some sozinha).
# Depois disso, apagar services/mock_search_engine.py.
# ============================================================================
engine = MockSearchEngine(repository)  # MOCK: trocar pelo SearchEngine real

# Initialization pipeline: runs once per process, when the app is imported.
vec_model = initialize()


@app.get("/")
def index():
    return render_template("index.html", examples=EXAMPLES)


@app.post("/api/search")
def search():
    payload = request.get_json(silent=True) or {}
    query = str(payload.get("query") or "").strip()

    if not query:
        return jsonify(error="Digite uma pergunta."), 400
    if len(query) > MAX_QUERY_LENGTH:
        return jsonify(error=f"A pergunta pode ter no máximo {MAX_QUERY_LENGTH} caracteres."), 400

    try:
        return jsonify(asdict(engine.search(query)))
    except psycopg.Error:
        app.logger.exception("Database error while searching")
        return jsonify(error="Não foi possível consultar o banco de dados."), 500


@app.get("/api/images")
def list_images():
    try:
        return jsonify(repository.list_images())
    except psycopg.Error:
        app.logger.exception("Database error while listing images")
        return jsonify(error="Não foi possível consultar o banco de dados."), 500


@app.get("/images/<int:image_id>")
def image(image_id: int):
    path = repository.get_image_path(image_id)
    if path is None:
        abort(404)
    # send_from_directory refuses paths that escape IMAGE_DIR
    return send_from_directory(IMAGE_DIR, path)


@app.get("/health")
def health():
    with psycopg.connect(DATABASE_URL, connect_timeout=3) as conn:
        conn.execute("SELECT 1")
    return jsonify(status="ok")
