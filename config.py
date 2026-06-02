import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()


def _normalize_database_url(raw_url: str) -> str:
    if raw_url.startswith("postgres://"):
        return raw_url.replace("postgres://", "postgresql+psycopg2://", 1)
    if raw_url.startswith("postgresql://") and "+psycopg2" not in raw_url:
        return raw_url.replace("postgresql://", "postgresql+psycopg2://", 1)
    return raw_url


def _database_url(default_url: str) -> str:
    return _normalize_database_url(os.getenv("DATABASE_URL") or os.getenv("DATABASE_URI") or default_url)


class BaseConfig:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-insecure-secret-key")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH", 5 * 1024 * 1024))
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)
    WTF_CSRF_TIME_LIMIT = 1800
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    RATELIMIT_STORAGE_URI = os.getenv("RATELIMIT_STORAGE_URI", "memory://")


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = _database_url("sqlite:///batch_community.db")


class ProductionConfig(BaseConfig):
    DEBUG = False
    SECRET_KEY = os.getenv("SECRET_KEY")  # Will be validated in get_config_class() if selected
    SQLALCHEMY_DATABASE_URI = _database_url("postgresql+psycopg2://user:password@localhost:5432/batch_community")
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_size": 5,
        "max_overflow": 10,
        "pool_pre_ping": True,
        "pool_recycle": 300,
    }
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_SECURE = True
    REMEMBER_COOKIE_HTTPONLY = True
    WTF_CSRF_ENABLED = True
    PREFERRED_URL_SCHEME = "https"


class TestingConfig(BaseConfig):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = os.getenv("TEST_DATABASE_URI", "sqlite:///:memory:")
    WTF_CSRF_ENABLED = True


def get_config_name() -> str:
    env_name = os.getenv("APP_ENV")
    if not env_name:
        raise ValueError("APP_ENV environment variable is missing. Must be set to 'development', 'production', or 'testing'.")
    
    env_name = env_name.lower()
    if env_name not in ["development", "production", "testing"]:
        raise ValueError(f"Invalid APP_ENV: {env_name}. Must be 'development', 'production', or 'testing'.")
    
    return env_name



def get_config_class():
    env_name = get_config_name()
    if env_name == "production":
        if not os.getenv("SECRET_KEY"):
            raise KeyError("SECRET_KEY environment variable is required when running in production mode!")
        if not (os.getenv("DATABASE_URL") or os.getenv("DATABASE_URI")):
            raise KeyError("DATABASE_URL environment variable is required when running in production mode!")
    mapping = {
        "development": DevelopmentConfig,
        "production": ProductionConfig,
        "testing": TestingConfig,
    }
    return mapping.get(env_name, DevelopmentConfig)
