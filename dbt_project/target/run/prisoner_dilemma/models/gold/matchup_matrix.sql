
  
    
    

    create  table
      "prisoner_dilemma"."main_gold"."matchup_matrix__dbt_tmp"
  
    as (
      -- models/gold/matchup_matrix.sql
-- Matrice de confrontation croisée : score moyen des deux côtés
-- pour chaque paire (strategy_a, strategy_b).
-- Utilisée pour la heatmap dans Streamlit.



WITH matches AS (
    SELECT * FROM "prisoner_dilemma"."main_silver"."stg_matches"
),

-- Normalise les paires pour éviter les doublons (A vs B = B vs A)
canonical AS (
    SELECT
        run_id,
        match_id,
        LEAST(strategy_a, strategy_b)       AS strat_1,
        GREATEST(strategy_a, strategy_b)    AS strat_2,

        -- Score de strat_1
        CASE
            WHEN strategy_a <= strategy_b THEN total_score_a
            ELSE total_score_b
        END AS score_strat_1,

        -- Score de strat_2
        CASE
            WHEN strategy_a <= strategy_b THEN total_score_b
            ELSE total_score_a
        END AS score_strat_2,

        -- Taux de coopération de strat_1
        CASE
            WHEN strategy_a <= strategy_b THEN coop_rate_a
            ELSE coop_rate_b
        END AS coop_rate_strat_1,

        -- Taux de coopération de strat_2
        CASE
            WHEN strategy_a <= strategy_b THEN coop_rate_b
            ELSE coop_rate_a
        END AS coop_rate_strat_2,

        winner,
        n_rounds
    FROM matches
),

aggregated AS (
    SELECT
        run_id,
        strat_1,
        strat_2,
        AVG(score_strat_1)          AS avg_score_strat_1,
        AVG(score_strat_2)          AS avg_score_strat_2,
        AVG(coop_rate_strat_1)      AS avg_coop_rate_strat_1,
        AVG(coop_rate_strat_2)      AS avg_coop_rate_strat_2,
        AVG(score_strat_1 - score_strat_2) AS avg_score_diff,

        -- Qui gagne généralement cette confrontation ?
        SUM(CASE WHEN winner = strat_1 THEN 1 ELSE 0 END) AS wins_strat_1,
        SUM(CASE WHEN winner = strat_2 THEN 1 ELSE 0 END) AS wins_strat_2,
        SUM(CASE WHEN winner = 'draw'  THEN 1 ELSE 0 END) AS draws,
        COUNT(*)                                           AS n_matchups

    FROM canonical
    GROUP BY run_id, strat_1, strat_2
)

SELECT * FROM aggregated
ORDER BY run_id, strat_1, strat_2
    );
  
  