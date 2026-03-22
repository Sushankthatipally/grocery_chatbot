from collections.abc import Generator

from pymongo import MongoClient
from pymongo.database import Database
from pymongo.errors import ConfigurationError

from app.core.config import settings

mongo_client = MongoClient(
    settings.mongodb_uri,
    serverSelectionTimeoutMS=5000,
)


def _get_database() -> Database:
    try:
        return mongo_client.get_default_database()
    except ConfigurationError:
        return mongo_client[settings.mongodb_database]


def get_db() -> Generator[Database, None, None]:
    yield _get_database()


def init_db() -> None:
    database = _get_database()
    mongo_client.admin.command("ping")
    database.receipts.create_index([("user_id", 1), ("uploaded_at", -1)])
    database.receipts.create_index([("status", 1)])
    database.chat_messages.create_index([("user_id", 1), ("created_at", -1)])


def close_db() -> None:
    mongo_client.close()
