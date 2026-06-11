
  
    
    

    create  table
      "prisoner_dilemma"."main_gold"."tournament_summary__dbt_tmp"
  
    as (
      -- models/gold/tournament_summary.sql
-- Classement final de toutes les stratégies sur l'ensemble du tournoi.
-- Chaque ligne = une stratégie avec son score total, taux de coopération,
-- nombre de victoires/défaites/nuls et rang.



WITH matches AS (
    SELECT * FROM "prisoner_dilemma"."main_silver"."stg_matches"
),

-- Vue du côté A (strategy_a est la stratégie d'intérêt)
side_a AS (
    SELECT
        run_id,
        strategy_a                      AS strategy,
        total_score_a                   AS match_score,
        coop_rate_a                     AS coop_rate,
        avg_score_a                     AS avg_score_per_turn,
        exploit_rate_a                  AS exploit_rate,
        CASE WHEN winner = strategy_a THEN 1 ELSE 0 END AS win,
        CASE WHEN winner = strategy_b THEN 1 ELSE 0 END AS loss,
        CASE WHEN winner = 'draw'     THEN 1 ELSE 0 END AS draw
    FROM matches
),

-- Vue du côté B (même stratégie jouée en position B)
side_b AS (
    SELECT
        run_id,
        strategy_b                      AS strategy,
        total_score_b                   AS match_score,
        coop_rate_b                     AS coop_rate,
        avg_score_b                     AS avg_score_per_turn,
        exploit_rate_b                  AS exploit_rate,
        CASE WHEN winner = strategy_b THEN 1 ELSE 0 END AS win,
        CASE WHEN winner = strategy_a THEN 1 ELSE 0 END AS loss,
        CASE WHEN winner = 'draw'     THEN 1 ELSE 0 END AS draw
    FROM matches
),

all_sides AS (
    SELECT * FROM side_a
    UNION ALL
    SELECT * FROM side_b
),

aggregated AS (
    SELECT
        run_id,
        strategy,
        SUM(match_score)                    AS total_score,
        AVG(avg_score_per_turn)             AS avg_score_per_turn,
        AVG(coop_rate)                      AS avg_coop_rate,
        AVG(exploit_rate)                   AS avg_exploit_rate,
        COUNT(*)                            AS n_matches,
        SUM(win)                            AS n_wins,
        SUM(loss)                           AS n_losses,
        SUM(draw)                           AS n_draws,
        SUM(win) * 1.0 / COUNT(*)           AS win_rate,
        (strategy LIKE 'ollama%')::INTEGER  AS is_ollama_agent
    FROM all_sides
    GROUP BY run_id, strategy
),

ranked AS (
    SELECT
        *,
        RANK() OVER (PARTITION BY run_id ORDER BY total_score DESC) AS rank
    FROM aggregated
)

SELECT * FROM ranked
ORDER BY run_id, rank
    );
  
  