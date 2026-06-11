"""
Script de bootstrap : crée le fichier DuckDB et les schémas
avant le premier `dbt run`.
À lancer après simulate.py et avant dbt run.
"""

import os
import sys
import glob
import logging
from pathlib import Path

import duckdb

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

ROOT = Path(__file__).parent
DUCKDB_PATH = os.environ.get("DUCKDB_PATH", str(ROOT / "data" / "prisoner_dilemma.duckdb"))
BRONZE_DIR = ROOT / "data" / "bronze"


def main():
    logger.info(f"Connexion à DuckDB : {DUCKDB_PATH}")
    conn = duckdb.connect(DUCKDB_PATH)

    # Création des schémas
    for schema in ("bronze", "silver", "gold"):
        conn.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
        logger.info(f"  Schéma '{schema}' OK")

    # Vérifie les Parquets disponibles
    parquet_files = glob.glob(str(BRONZE_DIR / "runs" / "*" / "turns.parquet"))
    if not parquet_files:
        logger.warning(
            "Aucun Parquet trouvé dans data/bronze/runs/. "
            "Lancez d'abord : python simulate.py"
        )
        sys.exit(1)

    logger.info(f"  {len(parquet_files)} fichier(s) Parquet détecté(s) :")
    total_rows = 0
    for f in parquet_files:
        count = conn.execute(f"SELECT COUNT(*) FROM read_parquet('{f}')").fetchone()[0]
        logger.info(f"    {Path(f).parent.name} → {count:,} lignes")
        total_rows += count

    logger.info(f"  Total : {total_rows:,} lignes prêtes pour dbt")

    conn.close()
    logger.info("Bootstrap terminé. Lancez maintenant : dbt run")


if __name__ == "__main__":
    main()
