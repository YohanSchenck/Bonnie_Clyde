"""
Moteur de tournoi du dilemme du prisonnier itératif.
- Lance tous les matchs round-robin entre les stratégies enregistrées
- Enregistre chaque tour dans un DataFrame Parquet (couche Bronze)
- Supporte le versioning des runs via run_id + timestamp
"""

import uuid
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import pandas as pd

from simulation.strategies import Strategy

logger = logging.getLogger(__name__)

# ── Matrice de gains standard ─────────────────────────────────────────────
# Clé : (décision_joueur1, décision_joueur2) → (gain_j1, gain_j2)
PAYOFF_MATRIX = {
    ("C", "C"): (3, 3),
    ("C", "D"): (0, 5),
    ("D", "C"): (5, 0),
    ("D", "D"): (1, 1),
}


def play_match(
    strategy_a: Strategy,
    strategy_b: Strategy,
    n_rounds: int,
    match_id: str,
    run_id: str,
) -> list[dict]:
    """
    Joue un match complet entre deux stratégies.
    Retourne la liste des enregistrements bruts (un par tour).
    """
    history_a: list[tuple[str, str]] = []  # (mon_coup, coup_adverse)
    history_b: list[tuple[str, str]] = []

    strategy_a.reset()
    strategy_b.reset()

    records = []

    for round_num in range(1, n_rounds + 1):
        move_a = strategy_a.decide(history_a)
        move_b = strategy_b.decide(history_b)

        score_a, score_b = PAYOFF_MATRIX[(move_a, move_b)]

        # Justification IA (None pour les stratégies codées)
        justification_a = getattr(strategy_a, "get_last_justification", lambda: None)()
        justification_b = getattr(strategy_b, "get_last_justification", lambda: None)()

        # Score cumulé
        prev_cum_a = records[-1]["cumulative_score_a"] if records else 0
        prev_cum_b = records[-1]["cumulative_score_b"] if records else 0

        records.append({
            "run_id": run_id,
            "match_id": match_id,
            "round": round_num,
            "strategy_a": strategy_a.name,
            "strategy_b": strategy_b.name,
            "move_a": move_a,
            "move_b": move_b,
            "score_a": score_a,
            "score_b": score_b,
            "cumulative_score_a": prev_cum_a + score_a,
            "cumulative_score_b": prev_cum_b + score_b,
            "justification_a": justification_a,
            "justification_b": justification_b,
        })

        history_a.append((move_a, move_b))
        history_b.append((move_b, move_a))

    return records


class Tournament:
    """
    Orchestre le tournoi round-robin complet.
    Chaque paire de stratégies joue exactement un match.
    """

    def __init__(
        self,
        strategies: list[Strategy],
        n_rounds: int = 2000,
        bronze_dir: str = "data/bronze",
        run_id: Optional[str] = None,
    ):
        self.strategies = strategies
        self.n_rounds = n_rounds
        self.bronze_dir = Path(bronze_dir)
        self.run_id = run_id or str(uuid.uuid4())[:8]
        self.started_at = datetime.now(timezone.utc).isoformat()
        self._records: list[dict] = []

    def run(self) -> pd.DataFrame:
        """Lance tous les matchs et retourne le DataFrame brut."""
        n = len(self.strategies)
        total_matches = n * (n - 1) // 2
        logger.info(
            f"Tournoi {self.run_id} – {n} stratégies, "
            f"{total_matches} matchs × {self.n_rounds} tours"
        )

        match_counter = 0
        for i in range(n):
            for j in range(i + 1, n):
                match_counter += 1
                sa, sb = self.strategies[i], self.strategies[j]
                match_id = f"{self.run_id}_m{match_counter:04d}"

                logger.info(
                    f"  [{match_counter}/{total_matches}] "
                    f"{sa.name} vs {sb.name}"
                )

                turns = play_match(sa, sb, self.n_rounds, match_id, self.run_id)
                self._records.extend(turns)

        df = pd.DataFrame(self._records)
        self._save_bronze(df)
        return df

    def _save_bronze(self, df: pd.DataFrame) -> Path:
        """
        Sauvegarde la couche Bronze.
        Chemin : data/bronze/runs/{run_id}/turns.parquet
        Un run = un dossier isolé → versioning naturel.
        """
        run_dir = self.bronze_dir / "runs" / self.run_id
        run_dir.mkdir(parents=True, exist_ok=True)

        # Fichier principal
        parquet_path = run_dir / "turns.parquet"
        df.to_parquet(parquet_path, index=False, engine="pyarrow")

        # Métadonnées du run
        meta = {
            "run_id": self.run_id,
            "started_at": self.started_at,
            "n_strategies": len(self.strategies),
            "strategy_names": [s.name for s in self.strategies],
            "n_rounds": self.n_rounds,
            "n_records": len(df),
            "payoff_matrix": {str(k): list(v) for k, v in PAYOFF_MATRIX.items()},
        }
        import json
        with open(run_dir / "meta.json", "w") as f:
            json.dump(meta, f, indent=2)

        logger.info(f"Bronze sauvegardé : {parquet_path} ({len(df):,} lignes)")
        return parquet_path

    @property
    def records(self) -> list[dict]:
        return self._records
