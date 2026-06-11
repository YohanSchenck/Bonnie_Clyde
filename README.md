# Dilemme du prisonnier itératif — Pipeline ETL/ELT

Projet M2 DATAE+IA — Ynov 2025-2026  
Simulation du tournoi d'Axelrod avec pipeline de données Bronze → Silver → Gold via **DuckDB + dbt + Streamlit**.

---

## Architecture

```
simulate.py               ← 1. Génère les données (Extract/Generate)
  └─ data/bronze/         ← Parquet brut, partitionné par run_id
       └─ runs/{run_id}/
            turns.parquet
            meta.json

dbt_project/              ← 2. Transformations (Transform)
  models/
    bronze/raw_turns.sql      ← Vue sur les Parquets
    silver/stg_turns.sql      ← Nettoyage + colonnes dérivées
    silver/stg_matches.sql    ← Agrégats par match
    silver/int_behavior.sql   ← Pardon, représailles, fenêtres glissantes
    gold/tournament_summary.sql ← Classement final
    gold/matchup_matrix.sql     ← Matrice de confrontation
    gold/behavioral_drift.sql   ← Évolution temporelle
    gold/forgiveness_index.sql  ← Index de clémence

data/prisoner_dilemma.duckdb   ← Base DuckDB (générée par dbt)

streamlit_app/app.py      ← 3. Visualisation (Load/Expose)
```

---

## Prérequis

- Python 3.11+
- [Ollama](https://ollama.com) (optionnel, pour les agents IA)

---

## Installation

```bash
# Cloner le dépôt
git clone <url-du-repo>
cd prisoner_dilemma

# Installer les dépendances
pip install -r requirements.txt
```

### Avec agents Ollama (optionnel)

```bash
# Installer Ollama : https://ollama.com
ollama pull llama3.2
```

---

## Utilisation

### Étape 1 — Simuler le tournoi

```bash
# Tournoi complet avec agents Ollama (2000 tours recommandés)
python simulate.py --rounds 2000

# Sans Ollama (stratégies codées uniquement)
python simulate.py --rounds 2000 --no-ollama

# Test rapide (200 tours)
python simulate.py --rounds 200 --no-ollama
```

Les données brutes sont écrites dans `data/bronze/runs/{run_id}/turns.parquet`.

### Étape 2 — Préparer DuckDB

```bash
python scripts/setup_duckdb.py
```

### Étape 3 — Exécuter les transformations dbt

```bash
cd dbt_project
dbt run
dbt test   # optionnel : valide les contraintes
```

### Étape 4 — Lancer le dashboard

```bash
streamlit run streamlit_app/app.py
```

Ouvrir [http://localhost:8501](http://localhost:8501)

---

## Stratégies disponibles

| Nom | Description |
|---|---|
| `always_cooperate` | Coopère toujours |
| `always_defect` | Trahit toujours |
| `tit_for_tat` | Imite le dernier coup adverse (stratégie d'Axelrod) |
| `tit_for_two_tats` | Ne trahit qu'après 2 trahisons consécutives |
| `grim_trigger` | Coopère jusqu'à la première trahison, puis trahit indéfiniment |
| `random` | Décision aléatoire 50/50 |
| `pavlov` | Win-Stay, Lose-Shift |
| `forgiving` | Pardonne après 2 coopérations consécutives de l'adversaire |
| `suspicious_tit_for_tat` | TfT mais commence par trahir |

### Agents IA Ollama

| Profil | Comportement |
|---|---|
| `empathic` | Coopératif, mais réactif aux abus |
| `calculator` | Rationnel, maximise le gain total |
| `vengeful` | Rancunier (proche de GrimTrigger) |
| `random_chaos` | Imprévisible |
| `pacifist` | Pacifiste absolu |

---

## Versioning des runs

Chaque exécution de `simulate.py` génère un `run_id` unique.  
Les Parquets sont partitionnés par run : `data/bronze/runs/{run_id}/`.  
Le modèle `raw_turns.sql` lit **tous les runs** via un glob DuckDB.  
Le dashboard permet de sélectionner un run spécifique via la sidebar.

Pour comparer deux runs :

```sql
-- Dans DuckDB
SELECT
    run_id,
    strategy,
    AVG(avg_coop_rate)   AS coop_rate,
    SUM(total_score)     AS score
FROM gold.tournament_summary
WHERE run_id IN ('run_abc', 'run_def')
GROUP BY run_id, strategy
ORDER BY run_id, score DESC;
```

---

## Matrice de gains

| A \ B | Coopère (C) | Trahit (D) |
|---|---|---|
| **Coopère (C)** | 3 / 3 | 0 / 5 |
| **Trahit (D)** | 5 / 0 | 1 / 1 |

---

## Structure du projet

```
prisoner_dilemma/
├── simulate.py                  # Point d'entrée principal
├── requirements.txt
├── README.md
├── simulation/
│   ├── strategies.py            # Stratégies codées classiques
│   ├── ollama_agent.py          # Agents IA via Ollama
│   └── tournament.py            # Moteur de tournoi + sauvegarde Bronze
├── data/
│   ├── bronze/                  # Parquets bruts (non versionné Git)
│   └── prisoner_dilemma.duckdb  # Base DuckDB (non versionné Git)
├── dbt_project/
│   ├── dbt_project.yml
│   ├── profiles.yml
│   └── models/
│       ├── bronze/
│       ├── silver/
│       └── gold/
├── streamlit_app/
│   └── app.py
└── scripts/
    └── setup_duckdb.py
```

---

## Références

- Robert Axelrod, *The Evolution of Cooperation* (1984)
- [Vidéo d'introduction (9 min)](https://www.youtube.com/watch?v=G9ER5bLxQEU)
