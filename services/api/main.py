from fastapi import FastAPI

app = FastAPI(
    title="Alert Platform API",
    version="0.1.0",
    docs_url=None,
    redoc_url=None,
)

@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "alert-platform-api",
        "version": "0.1.0",
    }

import os
import psycopg

@app.get("/health/db")
def database_health():
    with psycopg.connect(os.environ["DATABASE_URL"]) as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            result = cursor.fetchone()

    return {
        "status": "ok" if result == (1,) else "error",
        "database": "postgresql",
    }
