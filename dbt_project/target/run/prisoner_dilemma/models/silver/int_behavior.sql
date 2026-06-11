
  
    
    

    create  table
      "prisoner_dilemma"."main_silver"."int_behavior__dbt_tmp"
  
    as (
      -- models/silver/int_behavior.sql
-- Indicateurs comportementaux enrichis : forgiveness, revenge, memory window



WITH turns AS (
    SELECT * FROM "prisoner_dilemma"."main_silver"."stg_turns"
),

-- ── Détection du pardon (forgiveness) ─────────────────────────────────────
-- Un "pardon" se produit quand :
--   tour t-1 : l'adversaire a trahi (move_b = 'D')
--   tour t   : moi je coopère quand même (move_a = 'C')

forgiveness_events AS (
    SELECT
        t.run_id,
        t.match_id,
        t.round,
        t.strategy_a,
        t.strategy_b,
        t.move_a,
        t.move_b,
        t.cooperated_a,
        t.cooperated_b,
        t.outcome,
        t.mutual_cooperation,
        t.mutual_defection,
        t.a_exploits_b,
        t.b_exploits_a,
        t.round_bucket_100,
        t.is_ollama_a,
        t.is_ollama_b,
        t.score_a,
        t.score_b,
        t.cumulative_score_a,
        t.cumulative_score_b,
        t.justification_a,
        t.justification_b,

        -- Coup précédent de l'adversaire
        LAG(t.move_b, 1) OVER (
            PARTITION BY t.match_id ORDER BY t.round
        ) AS prev_move_b,

        LAG(t.move_a, 1) OVER (
            PARTITION BY t.match_id ORDER BY t.round
        ) AS prev_move_a,

        -- Pardon de A envers B : B avait trahi, A coopère
        CASE
            WHEN LAG(t.move_b, 1) OVER (PARTITION BY t.match_id ORDER BY t.round) = 'D'
                AND t.move_a = 'C'
            THEN 1 ELSE 0
        END AS a_forgives,

        -- Pardon de B envers A
        CASE
            WHEN LAG(t.move_a, 1) OVER (PARTITION BY t.match_id ORDER BY t.round) = 'D'
                AND t.move_b = 'C'
            THEN 1 ELSE 0
        END AS b_forgives,

        -- Représailles de A : A avait coopéré, B a trahi, A trahit maintenant
        CASE
            WHEN LAG(t.move_b, 1) OVER (PARTITION BY t.match_id ORDER BY t.round) = 'D'
                AND t.move_a = 'D'
            THEN 1 ELSE 0
        END AS a_retaliates,

        -- Représailles de B
        CASE
            WHEN LAG(t.move_a, 1) OVER (PARTITION BY t.match_id ORDER BY t.round) = 'D'
                AND t.move_b = 'D'
            THEN 1 ELSE 0
        END AS b_retaliates,

        -- Taux de coopération glissant sur les 50 derniers tours (côté A)
        AVG(t.cooperated_a::FLOAT) OVER (
            PARTITION BY t.match_id
            ORDER BY t.round
            ROWS BETWEEN 49 PRECEDING AND CURRENT ROW
        ) AS rolling_coop_rate_a,

        -- Taux de coopération glissant côté B
        AVG(t.cooperated_b::FLOAT) OVER (
            PARTITION BY t.match_id
            ORDER BY t.round
            ROWS BETWEEN 49 PRECEDING AND CURRENT ROW
        ) AS rolling_coop_rate_b

    FROM turns t
)

SELECT * FROM forgiveness_events
    );
  
  