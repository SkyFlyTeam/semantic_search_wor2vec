import logging
import os

import psycopg
from flask import Flask, jsonify

from bootstrap import initialize

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

DATABASE_URL = os.environ["DATABASE_URL"]

app = Flask(__name__)

# Initialization pipeline: runs once per process, when the app is imported.
vec_model = initialize()


@app.get("/")
def index():
    return "Semantic search - em construção"


@app.get("/health")
def health():
    with psycopg.connect(DATABASE_URL, connect_timeout=3) as conn:
        conn.execute("SELECT 1")
    return jsonify(status="ok")
