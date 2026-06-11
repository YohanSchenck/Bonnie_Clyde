
  
    
    

    create  table
      "prisoner_dilemma"."main_silver"."stg_matches__dbt_tmp"
  
    as (
      -- models/silver/stg_matches.sql
-- Agrégats par match (une ligne = une confrontation complète entre deux stratégies)



WITH turns AS (
    SELECT * FROM "prisoner_dilemma"."main_silver"."stg_turns"
),

match_stats AS (
    SELECT
        run_id,
        match_id,
        strategy_a,
        strategy_b,

        COUNT(*)                                        AS n_rounds,

        -- ── Scores finaux ──────────────────────────────────────────────
        MAX(cumulative_score_a)                         AS total_score_a,
        MAX(cumulative_score_b)                         AS total_score_b,
        AVG(score_a)                                    AS avg_score_a,
        AVG(score_b)                                    AS avg_score_b,

        -- ── Taux de coopération ────────────────────────────────────────
        AVG(cooperated_a)                               AS coop_rate_a,
        AVG(cooperated_b)                               AS coop_rate_b,

        -- ── Outcomes ──────────────────────────────────────────────────
        SUM(mutual_cooperation)                         AS n_mutual_coop,
        SUM(mutual_defection)                           AS n_mutual_defect,
        SUM(a_exploits_b)                               AS n_a_exploits,
        SUM(b_exploits_a)                               AS n_b_exploits,

        -- ── Ratio exploitation ────────────────────────────────────────
        SUM(a_exploits_b) * 1.0 / COUNT(*)             AS exploit_rate_a,
        SUM(b_exploits_a) * 1.0 / COUNT(*)             AS exploit_rate_b

    FROM turns
    GROUP BY run_id, match_id, strategy_a, strategy_b
),

with_winner AS (
    SELECT
        *,
        CASE
            WHEN total_score_a > total_score_b THEN strategy_a
            WHEN total_score_b > total_score_a THEN strategy_b
            ELSE 'draw'
        END AS winner,
        ABS(total_score_a - total_score_b) AS score_gap

    FROM match_stats
)

SELECT * FROM with_winner
    );
  
  