import os
import tempfile

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATABASE_PATH = os.path.join(BASE_DIR, "database", "planner.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "database", "schema.sql")
SEED_PATH = os.path.join(BASE_DIR, "database", "seed.sql")
SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-this-secret")


class BaseConfig:
    SECRET_KEY = SECRET_KEY
    DATABASE_PATH = DATABASE_PATH
    SCHEMA_PATH = SCHEMA_PATH
    SEED_PATH = SEED_PATH
    MAX_SEMESTER_CREDITS = 18
    TESTING = False
    DEBUG = False


class DevelopmentConfig(BaseConfig):
    DEBUG = True


class TestingConfig(BaseConfig):
    TESTING = True
    SECRET_KEY = "test-secret-key"

    @staticmethod
    def build_database_path():
        fd, path = tempfile.mkstemp(prefix="csai203_test_", suffix=".db")
        os.close(fd)
        return path


class ProductionConfig(BaseConfig):
    DEBUG = False


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
