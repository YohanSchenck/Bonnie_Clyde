"""
Point d'entrée principal du tournoi.
Usage :
    python simulate.py
    python simulate.py --rounds 500 --no-ollama
    python simulate.py --rounds 2000 --ollama-model mistral
"""

import argparse
import logging
import sys
from pathlib import Path

# Ajoute la racine au path
sys.path.insert(0, str(Path(__file__).parent))

from simulation.strategies import ALL_STRATEGIES
from simulation.tournament import Tournament

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


def parse_args():
    p = argparse.ArgumentParser(description="Tournoi du dilemme du prisonnier itératif")
    p.add_argument("--rounds", type=int, default=200,
                   help="Nombre de tours par match (défaut : 200, recommandé : 2000)")
    p.add_argument("--no-ollama", action="store_true",
                   help="Désactive les agents IA Ollama")
    p.add_argument("--ollama-model", type=str, default="llama3.2:3b",
                   help="Modèle Ollama à utiliser (défaut : llama3.2:3b)")
    p.add_argument("--run-id", type=str, default=None,
                   help="Identifiant de run (généré automatiquement si absent)")
    p.add_argument("--bronze-dir", type=str, default="data/bronze",
                   help="Dossier de sortie Bronze")
    return p.parse_args()


def build_strategies(use_ollama: bool, ollama_model: str):
    """Instancie toutes les stratégies du tournoi."""
    strategies = [cls() for cls in ALL_STRATEGIES.values()]

    if use_ollama:
        from simulation.ollama_agent import OllamaAgent, is_ollama_available

        if not is_ollama_available(ollama_model):
            logger.warning(
                f"Ollama non disponible ou modèle '{ollama_model}' absent. "
                f"Les agents IA seront ignorés.\n"
                f"  → Installez Ollama : https://ollama.com\n"
                f"  → Puis : ollama pull {ollama_model}"
            )
        else:
            logger.info(f"Ollama disponible – ajout des agents IA (modèle : {ollama_model})")
            from simulation.ollama_agent import AGENT_PROFILES
            for profile in AGENT_PROFILES:
                strategies.append(OllamaAgent(profile=profile, model=ollama_model))

    return strategies


def main():
    args = parse_args()

    logger.info("═" * 50)
    logger.info("  Tournoi – Dilemme du prisonnier itératif")
    logger.info("═" * 50)

    strategies = build_strategies(
        use_ollama=not args.no_ollama,
        ollama_model=args.ollama_model,
    )

    logger.info(f"Stratégies enregistrées ({len(strategies)}) :")
    for s in strategies:
        logger.info(f"  • {s.name}")

    tournament = Tournament(
        strategies=strategies,
        n_rounds=args.rounds,
        bronze_dir=args.bronze_dir,
        run_id=args.run_id,
    )

    df = tournament.run()

    logger.info("═" * 50)
    logger.info(f"Tournoi terminé. Run ID : {tournament.run_id}")
    logger.info(f"  {len(df):,} enregistrements générés")
    logger.info(f"  Parquet : data/bronze/runs/{tournament.run_id}/")
    logger.info("═" * 50)
    logger.info("Prochaine étape → dbt run")


if __name__ == "__main__":
    main()
