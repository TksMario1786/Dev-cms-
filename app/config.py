import os
from dataclasses import dataclass
from typing import List, Optional, Union

from dotenv import load_dotenv
from sqlalchemy.engine import URL

load_dotenv()

def _database_url() -> Union[str, URL]:
    database_url = os.getenv("DATABASE_URL")
    if database_url:
        if database_url.startswith(("postgres://", "postgresql://")):
            database_url = database_url.replace("postgres://", "postgresql+psycopg2://", 1)
            database_url = database_url.replace("postgresql://", "postgresql+psycopg2://", 1)
        return database_url
    return URL.create(
        drivername="postgresql+psycopg2",
        username=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", ""),
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.getenv("DB_NAME", "cms_db"),
    )


def _cors_origins() -> List[str]:
    origins = [
        origin.strip()
        for origin in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
        if origin.strip()
    ]
    if "*" in origins:
        raise ValueError("CORS_ORIGINS must contain exact origins; wildcard origins are not allowed")
    return origins


@dataclass(frozen=True)
class Settings:
    database_url: Union[str, URL]
    cors_origins: List[str]
    api_key: Optional[str]


settings = Settings(
    database_url=_database_url(),
    cors_origins=_cors_origins(),
    api_key=os.getenv("CMS_API_KEY") or None,
)
