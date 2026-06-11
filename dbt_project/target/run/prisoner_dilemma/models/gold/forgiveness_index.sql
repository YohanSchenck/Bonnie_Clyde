
  
    
    

    create  table
      "prisoner_dilemma"."main_gold"."forgiveness_index__dbt_tmp"
  
    as (
      -- models/gold/forgiveness_index.sql
-- Index de clémence : fréquence à laquelle une stratégie revient à la coopération
-- après avoir subi une trahison. Indicateur clé de la "bonté" d'une stratégie.



WITH behavior AS (
    SELECT * FROM "prisoner_dilemma"."main_silver"."int_behavior"
),

-- Occasions de pardon pour chaque stratégie côté A :
-- tours où l'adversaire venait de trahir (prev_move_b = 'D')
betrayal_responses_a AS (
    SELECT
        run_id,
        strategy_a                              AS strategy,
        SUM(a_forgives)                         AS n_forgiven,
        SUM(a_retaliates)                       AS n_retaliated,
        SUM(a_forgives) + SUM(a_retaliates)     AS n_betrayal_opportunities,
        AVG(a_forgives::FLOAT)                  AS forgiveness_index,
        AVG(a_retaliates::FLOAT)                AS retaliation_index
    FROM behavior
    WHERE prev_move_b = 'D'  -- seulement les tours après une trahison adverse
    GROUP BY run_id, strategy_a
),

betrayal_responses_b AS (
    SELECT
        run_id,
        strategy_b                              AS strategy,
        SUM(b_forgives)                         AS n_forgiven,
        SUM(b_retaliates)                       AS n_retaliated,
        SUM(b_forgives) + SUM(b_retaliates)     AS n_betrayal_opportunities,
        AVG(b_forgives::FLOAT)                  AS forgiveness_index,
        AVG(b_retaliates::FLOAT)                AS retaliation_index
    FROM behavior
    WHERE prev_move_a = 'D'
    GROUP BY run_id, strategy_b
),

combined AS (
    SELECT * FROM betrayal_responses_a
    UNION ALL
    SELECT * FROM betrayal_responses_b
),

aggregated AS (
    SELECT
        run_id,
        strategy,
        SUM(n_forgiven)                             AS total_forgiven,
        SUM(n_retaliated)                           AS total_retaliated,
        SUM(n_betrayal_opportunities)               AS total_betrayal_opportunities,

        -- Forgiveness index : prob. de coopérer après avoir été trahi
        AVG(forgiveness_index)                      AS forgiveness_index,

        -- Retaliation index : prob. de trahir après avoir été trahi
        AVG(retaliation_index)                      AS retaliation_index,

        -- Ratio forgive/retaliate (> 1 = stratégie clémente, < 1 = vindicative)
        CASE
            WHEN SUM(n_retaliated) > 0
            THEN SUM(n_forgiven)::FLOAT / SUM(n_retaliated)
            ELSE NULL
        END AS forgive_retaliate_ratio,

        -- Classification comportementale
        CASE
            WHEN AVG(forgiveness_index) >= 0.7 THEN 'très_clément'
            WHEN AVG(forgiveness_index) >= 0.4 THEN 'modéré'
            WHEN AVG(forgiveness_index) >= 0.1 THEN 'vindicatif'
            ELSE 'implacable'
        END AS behavior_class

    FROM combined
    GROUP BY run_id, strategy
)

SELECT * FROM aggregated
ORDER BY run_id, forgiveness_index DESC
    );
  
  