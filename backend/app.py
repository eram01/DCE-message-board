"""Message board REST API. Routes include the /api prefix because Nginx
forwards /api/... unchanged."""
import os

import psycopg
from flask import Flask, jsonify, request
from psycopg.rows import dict_row

app = Flask(__name__)
DATABASE_URL = os.environ["DATABASE_URL"]

MAX_AUTHOR = 50
MAX_BODY = 500


def connect():
    # A new connection per request is fine at this scale.
    return psycopg.connect(DATABASE_URL, row_factory=dict_row, connect_timeout=3)


def to_json(row):
    return {**row, "created_at": row["created_at"].isoformat()}


@app.get("/api/health")
def health():
    try:
        with connect() as conn:
            conn.execute("SELECT 1")
    except psycopg.OperationalError:
        return jsonify(status="error", db="unreachable"), 503
    return jsonify(status="ok", db="ok")


@app.get("/api/messages")
def list_messages():
    with connect() as conn:
        rows = conn.execute(
            "SELECT id, author, body, created_at FROM messages"
            " ORDER BY created_at DESC, id DESC"
        ).fetchall()
    return jsonify([to_json(r) for r in rows])


@app.post("/api/messages")
def create_message():
    data = request.get_json(silent=True) or {}
    author = str(data.get("author") or "").strip()
    body = str(data.get("body") or "").strip()

    if not author or not body:
        return jsonify(error="author and body are required"), 400
    if len(author) > MAX_AUTHOR or len(body) > MAX_BODY:
        return jsonify(error=f"author max {MAX_AUTHOR}, body max {MAX_BODY} characters"), 400

    with connect() as conn:
        row = conn.execute(
            "INSERT INTO messages (author, body) VALUES (%s, %s)"
            " RETURNING id, author, body, created_at",
            (author, body),
        ).fetchone()
    return jsonify(to_json(row)), 201
