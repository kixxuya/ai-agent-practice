"""Personal-schema PostgreSQL backend for the Chapter 01 RAG lab."""

import json
import math
import os
import re
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg import sql
from psycopg.rows import dict_row

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

EMBEDDING_DIM = 1536


def db_backend():
    backend = os.getenv("RAG_DB_BACKEND", "supabase")
    if backend not in ("supabase", "postgres"):
        raise ValueError("Invalid RAG_DB_BACKEND")
    return backend


def _schema():
    schema = os.environ["DB_SCHEMA"]
    if not re.fullmatch(r"ax2_[a-z0-9_]+", schema) or len(schema) > 63:
        raise ValueError("Invalid personal DB_SCHEMA")
    return schema


def get_table():
    return sql.Identifier(_schema(), "poc_chunks")


def get_connection():
    """Return a verified connection. Callers must use it in a with block."""
    if db_backend() != "postgres":
        raise ValueError("PostgreSQL backend is not selected")

    schema = _schema()
    user = os.environ["DB_USER"]
    expected_user = schema + "_user"
    if user.split(".", 1)[0] != expected_user:
        raise ValueError("DB_USER does not match DB_SCHEMA")

    sslmode = os.environ["DB_SSLMODE"]
    if sslmode not in ("require", "verify-ca", "verify-full"):
        raise ValueError("DB_SSLMODE must require TLS")

    conn = psycopg.connect(
        host=os.environ["DB_HOST"],
        port=int(os.environ["DB_PORT"]),
        dbname=os.environ["DB_NAME"],
        user=user,
        password=os.environ["DB_PASSWORD"],
        sslmode=sslmode,
        connect_timeout=10,
        row_factory=dict_row,
    )
    try:
        row = conn.execute(
            "SELECT current_user AS account, current_schema() AS schema"
        ).fetchone()
        if row["account"] != expected_user or row["schema"] != schema:
            raise ValueError("Connected DB account or schema mismatch")
        conn.execute("SET LOCAL statement_timeout = '30s'")
        return conn
    except Exception:
        conn.close()
        raise


def _vector_json(vector):
    if len(vector) != EMBEDDING_DIM:
        raise ValueError("Expected a 1536-dimensional embedding")
    values = [float(value) for value in vector]
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Embedding contains non-finite values")
    if not any(values):
        raise ValueError("Cosine search requires a nonzero vector")
    return json.dumps(values, allow_nan=False)


def upsert_chunks(rows):
    """Commit one supplied batch atomically, without automatic retries."""
    if not rows:
        return
    values = [
        (
            row["id"],
            row["source"],
            row["page"],
            row["content"],
            _vector_json(row["embedding"]),
        )
        for row in rows
    ]
    statement = sql.SQL("""
        INSERT INTO {} (id, source, page, content, embedding)
        VALUES (%s, %s, %s, %s, %s::extensions.vector)
        ON CONFLICT (id) DO UPDATE SET
            source = EXCLUDED.source,
            page = EXCLUDED.page,
            content = EXCLUDED.content,
            embedding = EXCLUDED.embedding
    """).format(get_table())
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.executemany(statement, values)


def search_chunks(vector, match_count=4):
    """Call the personal SECURITY INVOKER search function and return dicts."""
    if isinstance(match_count, bool) or not isinstance(match_count, int):
        raise ValueError("match_count must be an integer")
    count = min(max(match_count, 1), 10)
    encoded = _vector_json(vector)
    function = sql.Identifier(_schema(), "poc_match_chunks")
    statement = sql.SQL("""
        SELECT id, source, page, content, similarity
        FROM {}(%s::extensions.vector, %s)
        ORDER BY similarity DESC, id
    """).format(function)
    with get_connection() as conn:
        return conn.execute(statement, (encoded, count)).fetchall()
