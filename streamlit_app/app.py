"""
Dashboard Streamlit – Dilemme du prisonnier itératif
Lit les tables Gold depuis DuckDB et affiche les visualisations.
"""

import os
from pathlib import Path

import duckdb
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ── Configuration ─────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Dilemme du prisonnier – Tournoi",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded",
)

DUCKDB_PATH = os.environ.get(
    "DUCKDB_PATH",
    str(Path(__file__).parent.parent / "data" / "prisoner_dilemma.duckdb"),
)


# ── Connexion DuckDB (cached) ─────────────────────────────────────────────

@st.cache_resource
def get_connection():
    return duckdb.connect(DUCKDB_PATH, read_only=True)


@st.cache_data(ttl=60)
def query(_conn, sql: str) -> pd.DataFrame:
    return _conn.execute(sql).df()


# ── Chargement des données ────────────────────────────────────────────────

try:
    conn = get_connection()
except Exception as e:
    st.error(f"Impossible de se connecter à DuckDB : {e}")
    st.info(
        "Assurez-vous d'avoir lancé `python simulate.py` puis `dbt run` "
        "avant de démarrer ce dashboard."
    )
    st.stop()

# Liste des runs disponibles
runs_df = query(conn, "SELECT DISTINCT run_id FROM main_gold.tournament_summary ORDER BY run_id")
if runs_df.empty:
    st.warning("Aucun run trouvé. Lancez d'abord `python simulate.py && dbt run`.")
    st.stop()

available_runs = runs_df["run_id"].tolist()


# ── Sidebar ───────────────────────────────────────────────────────────────

with st.sidebar:
    st.title("⚖️ Dilemme du prisonnier")
    st.markdown("---")

    selected_run = st.selectbox(
        "Sélectionner un run",
        options=available_runs,
        index=len(available_runs) - 1,  # dernier run par défaut
    )

    st.markdown("---")
    st.markdown("**Explication des scores**")
    st.markdown("""
| Décision | Résultat |
|---|---|
| C + C | 3 + 3 |
| C + D | 0 + 5 |
| D + C | 5 + 0 |
| D + D | 1 + 1 |
""")
    st.markdown("---")
    st.caption("Basé sur l'expérience d'Axelrod (1981)")


# ── Chargement tables Gold ─────────────────────────────────────────────────

summary = query(conn, f"""
    SELECT * FROM main_gold.tournament_summary
    WHERE run_id = '{selected_run}'
    ORDER BY rank
""")

matchup = query(conn, f"""
    SELECT * FROM main_gold.matchup_matrix
    WHERE run_id = '{selected_run}'
""")

drift = query(conn, f"""
    SELECT * FROM main_gold.behavioral_drift
    WHERE run_id = '{selected_run}'
    ORDER BY strategy, round_bucket_100
""")

forgiveness = query(conn, f"""
    SELECT * FROM main_gold.forgiveness_index
    WHERE run_id = '{selected_run}'
    ORDER BY forgiveness_index DESC
""")


# ── Header ─────────────────────────────────────────────────────────────────

st.title("⚖️ Tournoi — Dilemme du prisonnier itératif")
st.caption(f"Run : `{selected_run}` • {len(summary)} stratégies")

# KPIs rapides
if not summary.empty:
    col1, col2, col3, col4 = st.columns(4)
    top = summary.iloc[0]
    with col1:
        st.metric("🥇 Meilleure stratégie", top["strategy"])
    with col2:
        st.metric("Score total", f"{top['total_score']:,.0f}")
    with col3:
        avg_coop = summary["avg_coop_rate"].mean()
        st.metric("Taux coop. moyen", f"{avg_coop:.1%}")
    with col4:
        n_ollama = summary["is_ollama_agent"].sum()
        st.metric("Agents Ollama", int(n_ollama))

st.markdown("---")


# ── Onglets ─────────────────────────────────────────────────────────────────

tab1, tab2, tab3, tab4 = st.tabs([
    "🏆 Classement",
    "🔥 Matrice de confrontation",
    "📈 Dérive comportementale",
    "🕊️ Index de clémence",
])


# ─────────────────────────────────────────────────────────────────────────────
# TAB 1 : Classement
# ─────────────────────────────────────────────────────────────────────────────

with tab1:
    st.subheader("Classement final des stratégies")

    col_left, col_right = st.columns([3, 2])

    with col_left:
        # Tableau de classement formaté
        display_cols = [
            "rank", "strategy", "total_score", "avg_score_per_turn",
            "avg_coop_rate", "n_wins", "n_losses", "n_draws", "win_rate",
        ]
        df_display = summary[display_cols].copy()
        df_display.columns = [
            "Rang", "Stratégie", "Score total", "Score/tour",
            "Taux coop.", "Victoires", "Défaites", "Nuls", "Win rate",
        ]
        df_display["Taux coop."] = df_display["Taux coop."].map("{:.1%}".format)
        df_display["Win rate"] = df_display["Win rate"].map("{:.1%}".format)
        df_display["Score/tour"] = df_display["Score/tour"].map("{:.2f}".format)
        st.dataframe(df_display, use_container_width=True, hide_index=True)

    with col_right:
        # Bar chart scores totaux
        fig = px.bar(
            summary.sort_values("rank"),
            x="strategy",
            y="total_score",
            color="avg_coop_rate",
            color_continuous_scale="RdYlGn",
            labels={
                "strategy": "Stratégie",
                "total_score": "Score total",
                "avg_coop_rate": "Taux coop.",
            },
            title="Score total par stratégie",
        )
        fig.update_layout(xaxis_tickangle=-45, height=400)
        st.plotly_chart(fig, use_container_width=True)

    # Scatter coopération vs performance
    st.subheader("Coopération vs Performance")
    fig2 = px.scatter(
        summary,
        x="avg_coop_rate",
        y="avg_score_per_turn",
        text="strategy",
        size="n_matches",
        color="is_ollama_agent",
        color_discrete_map={0: "#1D9E75", 1: "#7F77DD"},
        labels={
            "avg_coop_rate": "Taux de coopération moyen",
            "avg_score_per_turn": "Score moyen par tour",
            "is_ollama_agent": "Agent Ollama",
        },
        title="Coopération vs Score moyen par tour",
    )
    fig2.update_traces(textposition="top center")
    fig2.update_layout(height=450)
    st.plotly_chart(fig2, use_container_width=True)


# ─────────────────────────────────────────────────────────────────────────────
# TAB 2 : Matrice de confrontation
# ─────────────────────────────────────────────────────────────────────────────

with tab2:
    st.subheader("Matrice de confrontation (score moyen strat_1)")

    if matchup.empty:
        st.info("Aucune donnée de confrontation disponible.")
    else:
        # Pivot pour la heatmap
        pivot = matchup.pivot(
            index="strat_1", columns="strat_2", values="avg_score_diff"
        ).fillna(0)

        fig3 = px.imshow(
            pivot,
            color_continuous_scale="RdYlGn",
            color_continuous_midpoint=0,
            labels={"color": "Écart de score (strat_1 - strat_2)"},
            title="Avantage de strat_1 sur strat_2 (vert = strat_1 gagne)",
            aspect="auto",
        )
        fig3.update_layout(height=500)
        st.plotly_chart(fig3, use_container_width=True)

        st.subheader("Taux de coopération mutuelle")
        # Taux de coopération de strat_1 dans chaque confrontation
        pivot_coop = matchup.pivot(
            index="strat_1", columns="strat_2", values="avg_coop_rate_strat_1"
        ).fillna(0)

        fig4 = px.imshow(
            pivot_coop,
            color_continuous_scale="Blues",
            range_color=[0, 1],
            labels={"color": "Taux de coopération"},
            title="Taux de coopération de strat_1 face à strat_2",
            aspect="auto",
        )
        fig4.update_layout(height=500)
        st.plotly_chart(fig4, use_container_width=True)


# ─────────────────────────────────────────────────────────────────────────────
# TAB 3 : Dérive comportementale
# ─────────────────────────────────────────────────────────────────────────────

with tab3:
    st.subheader("Évolution du taux de coopération par tranche de 100 tours")

    if drift.empty:
        st.info("Aucune donnée de dérive disponible.")
    else:
        strategies_list = sorted(drift["strategy"].unique())
        selected_strategies = st.multiselect(
            "Stratégies à afficher",
            options=strategies_list,
            default=strategies_list,
        )

        drift_filtered = drift[drift["strategy"].isin(selected_strategies)]

        fig5 = px.line(
            drift_filtered,
            x="round_bucket_100",
            y="avg_coop_rate",
            color="strategy",
            markers=True,
            labels={
                "round_bucket_100": "Tranche de 100 tours",
                "avg_coop_rate": "Taux de coopération",
                "strategy": "Stratégie",
            },
            title="Dérive comportementale – taux de coopération dans le temps",
        )
        fig5.update_layout(
            yaxis_tickformat=".0%",
            yaxis_range=[0, 1],
            height=450,
        )
        st.plotly_chart(fig5, use_container_width=True)

        # Score moyen par tranche
        fig6 = px.line(
            drift_filtered,
            x="round_bucket_100",
            y="avg_score",
            color="strategy",
            markers=True,
            labels={
                "round_bucket_100": "Tranche de 100 tours",
                "avg_score": "Score moyen par tour",
                "strategy": "Stratégie",
            },
            title="Évolution du score moyen par tranche",
        )
        fig6.update_layout(height=400)
        st.plotly_chart(fig6, use_container_width=True)


# ─────────────────────────────────────────────────────────────────────────────
# TAB 4 : Index de clémence
# ─────────────────────────────────────────────────────────────────────────────

with tab4:
    st.subheader("Index de clémence (Forgiveness Index)")
    st.caption(
        "Probabilité de coopérer au tour suivant après avoir subi une trahison."
    )

    if forgiveness.empty:
        st.info("Aucune donnée de clémence disponible.")
    else:
        col_a, col_b = st.columns([2, 3])

        with col_a:
            display_cols_f = [
                "strategy", "forgiveness_index", "retaliation_index",
                "forgive_retaliate_ratio", "behavior_class",
                "total_betrayal_opportunities",
            ]
            df_f = forgiveness[display_cols_f].copy()
            df_f.columns = [
                "Stratégie", "Clémence", "Représailles",
                "Ratio F/R", "Classe", "Occasions",
            ]
            df_f["Clémence"] = df_f["Clémence"].map("{:.1%}".format)
            df_f["Représailles"] = df_f["Représailles"].map("{:.1%}".format)
            df_f["Ratio F/R"] = df_f["Ratio F/R"].map(
                lambda x: f"{x:.2f}" if pd.notna(x) else "N/A"
            )
            st.dataframe(df_f, use_container_width=True, hide_index=True)

        with col_b:
            # Scatter clémence vs représailles
            fig7 = px.scatter(
                forgiveness,
                x="forgiveness_index",
                y="retaliation_index",
                text="strategy",
                color="behavior_class",
                size="total_betrayal_opportunities",
                labels={
                    "forgiveness_index": "Index de clémence",
                    "retaliation_index": "Index de représailles",
                    "behavior_class": "Classe",
                },
                title="Clémence vs Représailles par stratégie",
            )
            fig7.update_traces(textposition="top center")
            fig7.update_layout(
                xaxis_range=[0, 1],
                yaxis_range=[0, 1],
                height=420,
            )
            # Ligne de référence F=R
            fig7.add_shape(
                type="line", x0=0, y0=0, x1=1, y1=1,
                line=dict(color="gray", dash="dash", width=1),
            )
            fig7.add_annotation(
                x=0.9, y=0.85, text="F = R", showarrow=False,
                font=dict(color="gray"), textangle=-45,
            )
            st.plotly_chart(fig7, use_container_width=True)

        # Bar chart forgiveness par classe
        fig8 = px.bar(
            forgiveness.sort_values("forgiveness_index"),
            x="strategy",
            y="forgiveness_index",
            color="behavior_class",
            labels={
                "strategy": "Stratégie",
                "forgiveness_index": "Index de clémence",
            },
            title="Index de clémence par stratégie",
        )
        fig8.update_layout(
            xaxis_tickangle=-45,
            yaxis_tickformat=".0%",
            yaxis_range=[0, 1],
            height=380,
        )
        st.plotly_chart(fig8, use_container_width=True)
