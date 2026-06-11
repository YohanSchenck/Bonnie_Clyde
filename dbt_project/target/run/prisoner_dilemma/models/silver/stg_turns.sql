
  
    
    

    create  table
      "prisoner_dilemma"."main_silver"."stg_turns__dbt_tmp"
  
    as (
      -- models/silver/stg_turns.sql
-- Couche Silver : nettoyage, typage strict, colonnes dérivées par tour



WITH source AS (
    SELECT * FROM "prisoner_dilemma"."main_bronze"."raw_turns"
),

cleaned AS (
    SELECT
        run_id,
        match_id,
        round,

        -- Nettoyage des noms de stratégies
        TRIM(LOWER(strategy_a))                     AS strategy_a,
        TRIM(LOWER(strategy_b))                     AS strategy_b,

        -- Normalisation des coups (C/D en majuscule)
        UPPER(TRIM(move_a))                         AS move_a,
        UPPER(TRIM(move_b))                         AS move_b,

        score_a,
        score_b,
        cumulative_score_a,
        cumulative_score_b,
        justification_a,
        justification_b

    FROM source
    WHERE
        -- Filtrage des lignes invalides
        move_a IN ('C', 'D')
        AND move_b IN ('C', 'D')
        AND round >= 1
        AND score_a >= 0
        AND score_b >= 0
),

enriched AS (
    SELECT
        *,

        -- ── Indicateurs de coopération ──────────────────────────────────
        (move_a = 'C')::INTEGER                     AS cooperated_a,
        (move_b = 'C')::INTEGER                     AS cooperated_b,

        -- Outcome du tour : CC / CD / DC / DD
        move_a || move_b                            AS outcome,

        -- Trahison mutuelle
        (move_a = 'D' AND move_b = 'D')::INTEGER   AS mutual_defection,

        -- Coopération mutuelle
        (move_a = 'C' AND move_b = 'C')::INTEGER   AS mutual_cooperation,

        -- Exploitation (A trahit, B coopère)
        (move_a = 'D' AND move_b = 'C')::INTEGER   AS a_exploits_b,
        (move_a = 'C' AND move_b = 'D')::INTEGER   AS b_exploits_a,

        -- ── Fenêtres temporelles pour behavioral_drift ─────────────────
        -- Tranche de 100 tours : 1-100, 101-200, etc.
        CEIL(round / 100.0)::INTEGER                AS round_bucket_100,

        -- ── Indicateur is_ollama ────────────────────────────────────────
        (strategy_a LIKE 'ollama%')::INTEGER        AS is_ollama_a,
        (strategy_b LIKE 'ollama%')::INTEGER        AS is_ollama_b

    FROM cleaned
)

SELECT * FROM enriched
    );
  
  