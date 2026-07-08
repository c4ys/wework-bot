"""
Piccolo ORM configuration.
Reads database URL from environment variable DATABASE_URL,
defaulting to a local Postgres connection.
"""
from piccolo.conf.apps import AppRegistry
from piccolo.engine.postgres import PostgresEngine

import os

DB = PostgresEngine(
    config={
        "database": os.getenv("POSTGRES_DB", "wework_bot"),
        "user": os.getenv("POSTGRES_USER", "wework_bot"),
        "password": os.getenv("POSTGRES_PASSWORD", "wework_bot"),
        "host": os.getenv("POSTGRES_HOST", "localhost"),
        "port": int(os.getenv("POSTGRES_PORT", "5432")),
    }
)

APP_REGISTRY = AppRegistry(
    apps=[
        "piccolo.apps.user",
        "app.piccolo_app",
    ]
)
