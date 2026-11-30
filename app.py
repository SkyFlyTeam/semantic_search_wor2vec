import os

import psycopg
from flask import Flask, jsonify

DATABASE_URL = os.environ["DATABASE_URL"]

app = Flask(__name__)


@app.get("/")
def index():
    return "Semantic search - em construção"


@app.get("/health")
def health():
    with psycopg.connect(DATABASE_URL, connect_timeout=3) as conn:
        conn.execute("SELECT 1")
    return jsonify(status="ok")
