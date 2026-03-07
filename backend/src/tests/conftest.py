import pytest
from pathlib import Path
from src.dao.db_connection import DBConnection
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


@pytest.fixture(scope="session", autouse=True)
def init_test_database():
    """
    Fixture exécutée UNE SEULE FOIS pour toute la session de test.
    Elle reconstruit la base de données locale à partir de init_db.sql.
    """
    base_dir = Path(__file__).resolve().parent.parent.parent
    sql_file_path = base_dir / "data" / "init_db.sql"

    if not sql_file_path.exists():
        logger.error(f"Fichier SQL introuvable au chemin : {sql_file_path}")
        return

    logger.info("=== INITIALISATION DE LA BASE DE DONNÉES DE TEST LOCALE ===")
    try:
        sql_script = sql_file_path.read_text(encoding="utf-8")

        with DBConnection().connection as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql_script)
            conn.commit()
        logger.info("=== BASE DE DONNÉES INITIALISÉE AVEC SUCCÈS ===")

    except Exception as e:
        logger.error(f"Erreur CRITIQUE lors de l'initialisation de la DB: {e}")
        raise e
