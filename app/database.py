from functools import lru_cache

from pymongo import MongoClient
from pymongo.database import Database

from app.config import mongo_db_name, mongo_uri


@lru_cache(maxsize=1)
def get_client() -> MongoClient:
    return MongoClient(mongo_uri(), serverSelectionTimeoutMS=4000)


def get_db() -> Database:
    return get_client()[mongo_db_name()]