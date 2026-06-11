
  
    
    

    create  table
      "prisoner_dilemma"."main_gold"."behavioral_drift__dbt_tmp"
  
    as (
      -- models/gold/behavioral_drift.sql
-- Évolution du taux de coopération par tranche de 100 tours.
-- Permet de détecter les "bascules" comportementales (Nash drift).



WITH behavior AS (
    SELECT * FROM "prisoner_dilemma"."main_silver"."int_behavior"
),

-- Agréger côté A par bucket
side_a AS (
    SELECT
        run_id,
        strategy_a                          AS strategy,
        round_bucket_100,
        AVG(cooperated_a::FLOAT)            AS coop_rate,
        AVG(a_forgives::FLOAT)              AS forgiveness_rate,
        AVG(a_retaliates::FLOAT)            AS retaliation_rate,
        AVG(score_a)                        AS avg_score,
        COUNT(*)                            AS n_turns
    FROM behavior
    GROUP BY run_id, strategy_a, round_bucket_100
),

-- Agréger côté B par bucket
side_b AS (
    SELECT
        run_id,
        strategy_b                          AS strategy,
        round_bucket_100,
        AVG(cooperated_b::FLOAT)            AS coop_rate,
        AVG(b_forgives::FLOAT)              AS forgiveness_rate,
        AVG(b_retaliates::FLOAT)            AS retaliation_rate,
        AVG(score_b)                        AS avg_score,
        COUNT(*)                            AS n_turns
    FROM behavior
    GROUP BY run_id, strategy_b, round_bucket_100
),

combined AS (
    SELECT * FROM side_a
    UNION ALL
    SELECT * FROM side_b
),

aggregated AS (
    SELECT
        run_id,
        strategy,
        round_bucket_100,
        -- Libellé lisible de la tranche (ex: "101-200")
        (round_bucket_100 - 1) * 100 + 1 || '-' ||
            round_bucket_100 * 100              AS round_range,
        AVG(coop_rate)                          AS avg_coop_rate,
        AVG(forgiveness_rate)                   AS avg_forgiveness_rate,
        AVG(retaliation_rate)                   AS avg_retaliation_rate,
        AVG(avg_score)                          AS avg_score,
        SUM(n_turns)                            AS total_turns
    FROM combined
    GROUP BY run_id, strategy, round_bucket_100
)

SELECT * FROM aggregated
ORDER BY run_id, strategy, round_bucket_100
    );
  
  