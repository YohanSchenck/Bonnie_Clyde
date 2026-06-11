-- models/bronze/raw_turns.sql
-- Couche Bronze : lit directement les fichiers Parquet générés par simulate.py
-- DuckDB supporte le glob sur les Parquet → un seul modèle couvre tous les runs

{{
  config(
    materialized = 'view',
    schema = 'bronze'
  )
}}

SELECT
    run_id,
    match_id,
    round,
    strategy_a,
    strategy_b,
    move_a,
    move_b,
    score_a,
    score_b,
    cumulative_score_a,
    cumulative_score_b,
    justification_a,
    justification_b
FROM read_parquet(
    '{{ env_var("BRONZE_PATH", "../data/bronze/runs/*/turns.parquet") }}',
    union_by_name = true
)
