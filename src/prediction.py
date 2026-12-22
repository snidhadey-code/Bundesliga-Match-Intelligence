
from pathlib import Path
import json
import joblib
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = ROOT / "models"


@st.cache_resource
def load_prediction_model():
    model = joblib.load(
        MODEL_DIR / "match_prediction_model.pkl"
    )
    features = joblib.load(
        MODEL_DIR / "model_features.pkl"
    )
    return model, features


@st.cache_data
def load_prediction_data():
    stats = pd.read_csv(
        MODEL_DIR / "latest_team_stats.csv"
    )

    importance = pd.read_csv(
        MODEL_DIR / "feature_importance.csv"
    )

    with open(
        MODEL_DIR / "model_metrics.json",
        encoding="utf-8"
    ) as file:
        metrics = json.load(file)

    return stats, importance, metrics


def render_prediction_page():

    st.title("⚽ Match Prediction")

    st.caption(
        "Machine learning based football outcome prediction"
    )

    try:
        model, features = load_prediction_model()
        stats, importance, metrics = load_prediction_data()

    except Exception as error:
        st.error(f"Unable to load model: {error}")
        return

    st.info(
        "Experimental Random Forest model using each team's "
        "last five recorded matches. Predictions are estimates, "
        "not guaranteed outcomes. Historical dashboard filters "
        "do not affect this prediction module."
    )

    # MODEL PERFORMANCE

    st.subheader("Model Performance")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Model Accuracy",
        f"{metrics['accuracy']:.2%}"
    )

    c2.metric(
        "Baseline Accuracy",
        f"{metrics['baseline_accuracy']:.2%}"
    )

    improvement = (
        metrics["accuracy"] -
        metrics["baseline_accuracy"]
    ) * 100

    c3.metric(
        "Improvement",
        f"{improvement:+.2f} pp"
    )

    c4.metric(
        "Test Matches",
        f"{metrics['testing_matches']:,}"
    )

    st.divider()

    # MATCH SELECTION

    st.subheader("Select Match")

    leagues = sorted(
        stats["league_shortcut"].dropna().unique()
    )

    league = st.selectbox(
        "Select League",
        leagues,
        key="prediction_league"
    )

    league_stats = stats[
        stats["league_shortcut"] == league
    ]

    teams = sorted(
        league_stats["team_name"].dropna().unique()
    )

    if len(teams) < 2:
        st.warning("Not enough teams available.")
        return

    left, right = st.columns(2)

    with left:
        home_team = st.selectbox(
            "Home Team",
            teams,
            key="prediction_home"
        )

    away_options = [
        team for team in teams
        if team != home_team
    ]

    with right:
        away_team = st.selectbox(
            "Away Team",
            away_options,
            key="prediction_away"
        )

    home = league_stats[
        league_stats["team_name"] == home_team
    ].iloc[0]

    away = league_stats[
        league_stats["team_name"] == away_team
    ].iloc[0]

    st.caption(
        "Teams are drawn from historical records and may "
        "not belong to the current league roster."
    )

    # TEAM COMPARISON

    st.subheader("Recent Team Performance")

    comparison = pd.DataFrame({
        "Metric": [
            "Average Points",
            "Average Goals Scored",
            "Average Goals Conceded",
            "Win Rate (%)"
        ],
        home_team: [
            home["avg_points"],
            home["avg_goals"],
            home["avg_conceded"],
            home["win_rate"] * 100
        ],
        away_team: [
            away["avg_points"],
            away["avg_goals"],
            away["avg_conceded"],
            away["win_rate"] * 100
        ]
    })

    st.dataframe(
        comparison.round(2),
        use_container_width=True,
        hide_index=True
    )

    # PREDICTION FEATURES

    values = {
        "home_avg_points": home["avg_points"],
        "home_avg_goals": home["avg_goals"],
        "home_avg_conceded": home["avg_conceded"],
        "home_win_rate": home["win_rate"],

        "away_avg_points": away["avg_points"],
        "away_avg_goals": away["avg_goals"],
        "away_avg_conceded": away["avg_conceded"],
        "away_win_rate": away["win_rate"],

        "points_difference":
            home["avg_points"] - away["avg_points"],

        "attack_difference":
            home["avg_goals"] - away["avg_goals"],

        "defence_difference":
            away["avg_conceded"] - home["avg_conceded"]
    }

    input_data = pd.DataFrame(
        [values],
        columns=features
    )

    # GENERATE PREDICTION

    if st.button(
        "Predict Match Outcome",
        type="primary",
        use_container_width=True
    ):

        prediction = model.predict(input_data)[0]

        probabilities = model.predict_proba(
            input_data
        )[0]

        probability_map = dict(
            zip(model.classes_, probabilities)
        )

        home_prob = probability_map.get(
            "Home Win", 0
        )

        draw_prob = probability_map.get(
            "Draw", 0
        )

        away_prob = probability_map.get(
            "Away Win", 0
        )

        st.subheader("Prediction Results")

        p1, p2, p3 = st.columns(3)

        p1.metric(
            f"{home_team} Win",
            f"{home_prob:.1%}"
        )

        p2.metric(
            "Draw",
            f"{draw_prob:.1%}"
        )

        p3.metric(
            f"{away_team} Win",
            f"{away_prob:.1%}"
        )

        if prediction == "Home Win":
            result = f"{home_team} Win"

        elif prediction == "Away Win":
            result = f"{away_team} Win"

        else:
            result = "Draw"

        st.success(
            f"Most likely model outcome: {result}"
        )

        probability_df = pd.DataFrame({
            "Outcome": [
                f"{home_team} Win",
                "Draw",
                f"{away_team} Win"
            ],
            "Probability": [
                home_prob * 100,
                draw_prob * 100,
                away_prob * 100
            ]
        })

        fig = px.bar(
            probability_df,
            x="Outcome",
            y="Probability",
            color="Outcome",
            text_auto=".1f",
            color_discrete_sequence=[
                "#D62828",
                "#F4A261",
                "#264653"
            ]
        )

        fig.update_layout(
            title="Match Outcome Probabilities",
            showlegend=False,
            yaxis_range=[0, 100],
            yaxis_title="Probability (%)"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    st.divider()

    # MODEL EVALUATION

    st.subheader("Model Evaluation")

    evaluation = pd.DataFrame({
        "Model": [
            "Random Forest",
            "Majority Class Baseline"
        ],
        "Accuracy": [
            metrics["accuracy"] * 100,
            metrics["baseline_accuracy"] * 100
        ]
    })

    fig_accuracy = px.bar(
        evaluation,
        x="Model",
        y="Accuracy",
        color="Model",
        text_auto=".2f",
        color_discrete_sequence=[
            "#D62828",
            "#6C757D"
        ]
    )

    fig_accuracy.update_layout(
        title="Accuracy vs Baseline",
        showlegend=False,
        yaxis_range=[0, 100],
        yaxis_title="Accuracy (%)"
    )

    st.plotly_chart(
        fig_accuracy,
        use_container_width=True
    )

    # FEATURE IMPORTANCE

    st.subheader("Feature Importance")

    fig_importance = px.bar(
        importance.sort_values("importance"),
        x="importance",
        y="feature",
        orientation="h",
        color="importance",
        color_continuous_scale="Reds"
    )

    fig_importance.update_layout(
        xaxis_title="Importance",
        yaxis_title="Feature",
        coloraxis_showscale=False
    )

    st.plotly_chart(
        fig_importance,
        use_container_width=True
    )

    # CONFUSION MATRIX

    st.subheader("Confusion Matrix")

    labels = metrics["classes"]
    matrix = metrics["confusion_matrix"]

    fig_matrix = go.Figure(
        data=go.Heatmap(
            z=matrix,
            x=labels,
            y=labels,
            colorscale="Reds",
            text=matrix,
            texttemplate="%{text}"
        )
    )

    fig_matrix.update_layout(
        xaxis_title="Predicted Outcome",
        yaxis_title="Actual Outcome"
    )

    st.plotly_chart(
        fig_matrix,
        use_container_width=True
    )

    # CLASSIFICATION REPORT

    with st.expander("Detailed Classification Report"):

        report = pd.DataFrame(
            metrics["classification_report"]
        ).transpose()

        st.dataframe(
            report.round(4),
            use_container_width=True
        )

        st.write(
            "Log Loss:",
            round(metrics["log_loss"], 4)
        )

        st.write(
            "Training Matches:",
            metrics["training_matches"]
        )

        st.write(
            "Testing Matches:",
            metrics["testing_matches"]
        )

    st.caption(
        "Model: Random Forest | "
        "Historical performance features | "
        "Chronological train-test split"
    )
