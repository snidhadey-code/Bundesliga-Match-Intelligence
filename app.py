
from pathlib import Path

import streamlit as st
import pandas as pd
import plotly.express as px
import numpy as np
from src.prediction import render_prediction_page
# PAGE CONFIGURATION
st.set_page_config(
    page_title="Bundesliga Match Intelligence",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="expanded"
)

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data" / "analytics"

COLORS = ["#D20515", "#222222", "#888888",
          "#E8A317", "#4472C4", "#239B56"]

px.defaults.template = "plotly_white"
px.defaults.color_discrete_sequence = COLORS

# CUSTOM STYLING
st.markdown("""
<style>
.stApp {
    background-color: #F5F6F8;
}
[data-testid="stSidebar"] {
    background-color: #181818;
}
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] p {
    color: white;
}
[data-testid="stMetric"] {
    background-color: white;
    padding: 18px;
    border-radius: 10px;
    border-left: 5px solid #D20515;
    box-shadow: 0 2px 8px #00000012;
}
[data-testid="stMetricLabel"],
[data-testid="stMetricValue"] {
    color: #222222;
}
.main-banner {
    background: linear-gradient(110deg, #D20515, #85000A, #181818);
    padding: 28px;
    border-radius: 12px;
    color: white;
    margin-bottom: 22px;
}
.main-banner h1 {
    color: white;
    margin: 0;
}
.main-banner p {
    color: white;
    margin-top: 8px;
}
</style>
""", unsafe_allow_html=True)

# LOAD DATA
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

load_dotenv()

data_source = st.sidebar.radio(
    "Data Source",
    ["CSV", "PostgreSQL"]
)

@st.cache_resource
def get_engine():
    return create_engine(
        URL.create(
            drivername="postgresql+psycopg2",
            username="postgres",
            password=os.getenv("DB_PASSWORD"),
            host="127.0.0.1",
            port=5432,
            database="capstone"
        ),
        connect_args={"connect_timeout": 5}
    )

@st.cache_data(ttl=300)
def load_data(name, source=data_source):
    if source == "PostgreSQL":
        if not name.isidentifier():
            raise ValueError("Invalid view name")

        with get_engine().connect() as conn:
            return pd.read_sql(
                text(f'SELECT * FROM public."vw_{name}"'),
                conn
            )

    return pd.read_csv(
        DATA_DIR / f"vw_{name}.csv",
        encoding="utf-8-sig"
    )

try:
    matches = load_data("match_details")
    seasons = load_data("season_summary")
    standings = load_data("league_standings")
    team_matches = load_data("team_match_performance")
    home_away = load_data("home_away_performance")
    scorers = load_data("top_scorers")
    goals = load_data("goal_details")
    timing = load_data("goal_timing")
    outcomes = load_data("match_outcomes")
    venues = load_data("venue_analysis")
except Exception as e:
    st.error(f"Unable to load analytical data: {e}")
    st.stop()

# SIDEBAR
st.sidebar.title("⚽ Bundesliga")
st.sidebar.caption("MATCH INTELLIGENCE PLATFORM")

pages = [
    "Executive Overview",
    "League Standings",
    "Team Intelligence",
    "Match Explorer",
    "Player Analytics",
    "Goal Analysis",
    "Home vs Away",
    "Stadium Analytics",
    "Data Quality",
    "Match Prediction"
]

page = st.sidebar.radio("Navigation", pages)

st.sidebar.divider()
st.sidebar.header("Global Filters")

league_options = sorted(
    matches["league_shortcut"].dropna().unique().tolist()
)

league = st.sidebar.selectbox(
    "Select League",
    ["All"] + league_options,
    format_func=lambda x: {
        "bl1": "Bundesliga",
        "bl2": "2. Bundesliga"
    }.get(x, x)
)

league_data = matches.copy()

if league != "All":
    league_data = league_data[
        league_data["league_shortcut"] == league
    ]

season_options = sorted(
    league_data["season_start_year"]
    .dropna().astype(int).unique().tolist(),
    reverse=True
)

season = st.sidebar.selectbox(
    "Select Season",
    ["All"] + season_options,
    format_func=lambda x: (
        "All Seasons" if x == "All"
        else f"{x}/{str(x + 1)[-2:]}"
    )
)

def apply_filters(df):
    result = df.copy()

    if league != "All":
        result = result[
            result["league_shortcut"] == league
        ]

    if season != "All":
        result = result[
            result["season_start_year"] == season
        ]

    return result

m = apply_filters(matches)
s = apply_filters(seasons)
ls = apply_filters(standings)
tm = apply_filters(team_matches)
ha = apply_filters(home_away)
sc = apply_filters(scorers)
g = apply_filters(goals)
gt = apply_filters(timing)
mo = apply_filters(outcomes)
v = apply_filters(venues)

st.sidebar.divider()
st.sidebar.caption("Built with Python, PostgreSQL and Streamlit")
st.sidebar.caption("Developed by Snigdha Dey")

# HELPER FUNCTIONS
def chart(fig):
    fig.update_layout(
        paper_bgcolor="white",
        plot_bgcolor="white",
        font=dict(color="#222222"),
        margin=dict(l=20, r=20, t=55, b=20),
        legend_title_text=""
    )
    st.plotly_chart(fig, use_container_width=True)

def table(df, filename):
    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "Download CSV",
        df.to_csv(index=False).encode("utf-8-sig"),
        file_name=filename,
        mime="text/csv",
        key=filename
    )

def number(value, decimals=0):
    if pd.isna(value):
        return "N/A"
    return f"{value:,.{decimals}f}"

def banner(title, subtitle):
    st.markdown(
        f"""
        <div class="main-banner">
            <h1>{title}</h1>
            <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True
    )

# 1. EXECUTIVE OVERVIEW
if page == "Executive Overview":

    banner(
        "⚽ Bundesliga Match Intelligence",
        "Football analytics | Performance | Trends | Insights"
    )

    total_matches = m["match_id"].nunique()
    total_goals = m["total_goals"].sum()
    avg_goals = m["total_goals"].mean()

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Matches", number(total_matches))
    c2.metric("Total Goals", number(total_goals))
    c3.metric("Goals per Match", number(avg_goals, 2))
    c4.metric("Average Attendance",
              number(m["attendance"].mean()))

    st.divider()

    c1, c2 = st.columns(2)

    with c1:
        trend = m.groupby(
            ["season_start_year", "league_shortcut"],
            as_index=False
        )["total_goals"].sum()

        chart(px.line(
            trend,
            x="season_start_year",
            y="total_goals",
            color="league_shortcut",
            markers=True,
            title="Season-wise Goal Trends"
        ))

    with c2:
        result = m["match_outcome"].value_counts().reset_index()
        result.columns = ["Outcome", "Matches"]

        chart(px.pie(
            result,
            names="Outcome",
            values="Matches",
            hole=0.55,
            title="Match Outcome Distribution"
        ))

    c1, c2 = st.columns(2)

    with c1:
        top_teams = ls.groupby(
            "team_name", as_index=False
        )["points"].sum().nlargest(10, "points")

        chart(px.bar(
            top_teams.sort_values("points"),
            x="points",
            y="team_name",
            orientation="h",
            title="Top 10 Teams by Total Points"
        ))

    with c2:
        attendance = m.groupby(
            ["season_start_year", "league_shortcut"],
            as_index=False
        )["attendance"].mean()

        chart(px.line(
            attendance,
            x="season_start_year",
            y="attendance",
            color="league_shortcut",
            markers=True,
            title="Average Attendance Trends"
        ))

    st.subheader("Season Summary")
    table(s, "season_summary.csv")

# 2. LEAGUE STANDINGS
elif page == "League Standings":

    banner(
        "🏆 League Standings",
        "Explore team rankings, points and goal differences"
    )

    if ls.empty:
        st.warning("No standings available.")
        st.stop()

    if league == "All":
        selected_league = st.selectbox(
            "Standings League",
            sorted(ls["league_shortcut"].unique())
        )
        ls = ls[ls["league_shortcut"] == selected_league]

    if season == "All":
        selected_season = st.selectbox(
            "Standings Season",
            sorted(ls["season_start_year"].unique(),
                   reverse=True)
        )
        ls = ls[ls["season_start_year"] == selected_season]

    ls = ls.sort_values("league_rank")

    c1, c2, c3 = st.columns(3)
    c1.metric("Teams", ls["team_id"].nunique())
    c2.metric("Leading Team", ls.iloc[0]["team_name"])
    c3.metric("Highest Points", number(ls["points"].max()))

    chart(px.bar(
        ls,
        x="team_name",
        y="points",
        color="goal_difference",
        title="League Points and Goal Difference",
        color_continuous_scale="RdYlGn"
    ))

    st.subheader("League Table")

    table(ls[[
        "league_rank", "team_name", "matches_played",
        "wins", "draws", "losses", "goals_for",
        "goals_against", "goal_difference", "points"
    ]], "league_standings.csv")

# 3. TEAM INTELLIGENCE
elif page == "Team Intelligence":

    banner(
        "📊 Team Intelligence",
        "Evaluate individual team performance"
    )

    teams = sorted(tm["team_name"].dropna().unique())

    if not teams:
        st.warning("No team data available.")
        st.stop()

    team = st.selectbox("Select Team", teams)

    t = tm[tm["team_name"] == team]

    wins = (t["result"] == "Win").sum()
    draws = (t["result"] == "Draw").sum()
    losses = (t["result"] == "Loss").sum()

    # Handle alternative result labels
    result_labels = t["result"].astype(str).str.lower()
    wins = result_labels.isin(["win", "w", "won"]).sum()
    draws = result_labels.isin(["draw", "d"]).sum()
    losses = result_labels.isin(["loss", "l", "lost"]).sum()

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Matches Played", len(t))
    c2.metric("Wins", number(wins))
    c3.metric("Total Points", number(t["points"].sum()))
    c4.metric(
        "Win Rate",
        f"{wins / len(t) * 100:.1f}%" if len(t) else "N/A"
    )

    c1, c2 = st.columns(2)

    with c1:
        results = t["result"].value_counts().reset_index()
        results.columns = ["Result", "Matches"]

        chart(px.pie(
            results,
            names="Result",
            values="Matches",
            hole=0.5,
            title="Team Result Distribution"
        ))

    with c2:
        trend = t.groupby(
            "season_start_year", as_index=False
        )[["goals_for", "goals_against"]].sum()

        chart(px.bar(
            trend,
            x="season_start_year",
            y=["goals_for", "goals_against"],
            barmode="group",
            title="Goals Scored vs Conceded"
        ))

    points = t.groupby(
        "season_start_year", as_index=False
    )["points"].sum()

    chart(px.line(
        points,
        x="season_start_year",
        y="points",
        markers=True,
        title="Team Points Across Seasons"
    ))

    st.subheader("Match-level Performance")
    table(t, "team_performance.csv")

# 4. MATCH EXPLORER
elif page == "Match Explorer":

    banner(
        "🔎 Match Explorer",
        "Search historical matches and explore scorelines")

    search = st.text_input("Search by team or stadium")

    matches = m.copy()

    if search:
        mask = (
            matches["home_team"].str.contains(search, case=False, na=False, regex=False)
            | matches["away_team"].str.contains(search, case=False, na=False, regex=False)
            | matches["stadium"].str.contains(search, case=False, na=False, regex=False)
        )
        matches = matches[mask]

    st.metric("Matching Fixtures", len(matches))

    st.dataframe(matches, use_container_width=True, hide_index=True)

    st.download_button(
        "Download Match Data",
        matches.to_csv(index=False),
        "match_data.csv",
        "text/csv"
    )


# 5. PLAYER ANALYTICS
elif page == "Player Analytics":

    banner(
        "Player Analytics",
        "Explore leading goal scorers and scoring performance"
    )

    players = sc.groupby("scorer_name", as_index=False).agg(
        total_goals=("total_goals", "sum"),
        penalty_goals=("penalty_goals", "sum"),
        scoring_matches=("scoring_matches", "sum")
    )

    players = players.sort_values("total_goals", ascending=False)

    top_n = st.slider("Number of players", 5, 30, 10)

    fig = px.bar(
        players.head(top_n),
        x="total_goals",
        y="scorer_name",
        orientation="h",
        color="total_goals",
        title="Leading Goal Scorers",
        color_continuous_scale="Reds"
    )

    fig.update_layout(yaxis=dict(autorange="reversed"))

    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(players, use_container_width=True, hide_index=True)


# 6. GOAL ANALYSIS
elif page == "Goal Analysis":

    banner(
        "Goal Analysis",
        "Understand scoring patterns and goal timing"
    )

    timing = gt.groupby("goal_interval", as_index=False)[
        ["total_goals", "penalty_goals", "own_goals"]
    ].sum()

    c1, c2, c3 = st.columns(3)

    c1.metric("Total Goals", int(timing["total_goals"].sum()))
    c2.metric("Penalty Goals", int(timing["penalty_goals"].sum()))
    c3.metric("Own Goals", int(timing["own_goals"].sum()))

    fig = px.bar(
        timing,
        x="goal_interval",
        y="total_goals",
        color="total_goals",
        title="Goals by Match Interval",
        color_continuous_scale="Reds"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(timing, use_container_width=True, hide_index=True)

    st.subheader("Individual Goal Records")

    st.dataframe(g, use_container_width=True, hide_index=True)


# 7. HOME VS AWAY
elif page == "Home vs Away":

    banner(
        "Home vs Away",
        "Compare home advantage and away performance"
    )

    comparison = ha.groupby("location", as_index=False)[
        ["matches_played", "wins", "draws", "losses",
         "goals_scored", "goals_conceded", "points"]
    ].sum()

    comparison["win_percentage"] = (
        comparison["wins"]
        / comparison["matches_played"].replace(0, float("nan"))
        * 100
    ).round(2)

    fig = px.bar(
        comparison,
        x="location",
        y=["wins", "draws", "losses"],
        barmode="group",
        title="Home and Away Results"
    )

    st.plotly_chart(fig, use_container_width=True)

    fig2 = px.bar(
        comparison,
        x="location",
        y="win_percentage",
        color="location",
        title="Win Percentage by Location"
    )

    st.plotly_chart(fig2, use_container_width=True)

    st.dataframe(comparison, use_container_width=True, hide_index=True)

    st.subheader("Team-Level Performance")

    st.dataframe(ha, use_container_width=True, hide_index=True)


# 8. STADIUM ANALYTICS
elif page == "Stadium Analytics":

    banner(
        "Stadium Analytics",
        "Explore venues, attendance and scoring trends"
    )

    venues = v.groupby(
        ["stadium", "city"], as_index=False
    ).agg(
        matches_hosted=("matches_hosted", "sum"),
        total_goals=("total_goals", "sum"),
        attendance_records=("attendance_records", "sum"),
        total_reported_attendance=("total_reported_attendance", "sum")
    )

    venues["avg_attendance"] = (
        venues["total_reported_attendance"]
        / venues["attendance_records"].replace(0, float("nan"))
    ).round(2)

    venues = venues.sort_values("matches_hosted", ascending=False)

    fig = px.bar(
        venues.head(15),
        x="matches_hosted",
        y="stadium",
        orientation="h",
        color="matches_hosted",
        title="Top 15 Stadiums by Matches Hosted",
        color_continuous_scale="Reds"
    )

    fig.update_layout(yaxis=dict(autorange="reversed"))

    st.plotly_chart(fig, use_container_width=True)

    attendance = venues.dropna(subset=["avg_attendance"])

    if not attendance.empty:
        fig2 = px.bar(
            attendance.nlargest(15, "avg_attendance"),
            x="avg_attendance",
            y="stadium",
            orientation="h",
            title="Stadiums by Average Reported Attendance"
        )

        fig2.update_layout(yaxis=dict(autorange="reversed"))

        st.plotly_chart(fig2, use_container_width=True)

    st.dataframe(venues, use_container_width=True, hide_index=True)


# 9. DATA QUALITY
elif page == "Data Quality":

    banner(
        "Data Quality",
        "Monitor dataset completeness and validation"
    )

    from pathlib import Path

    root = Path(__file__).resolve().parent

    records = []

    for file in sorted((root / "data" / "analytics").glob("*.csv")):

        df = pd.read_csv(file)

        records.append({
            "Dataset": file.name,
            "Rows": len(df),
            "Columns": len(df.columns),
            "Missing Values": int(df.isna().sum().sum()),
            "Duplicate Rows": int(df.duplicated().sum())
        })

    quality = pd.DataFrame(records)

    st.metric("Analytics Datasets", len(quality))

    st.dataframe(quality, use_container_width=True, hide_index=True)

    validation_path = root / "docs" / "validation_results.csv"

    if validation_path.exists():

        st.subheader("Database Validation Results")

        validation = pd.read_csv(validation_path)

        st.dataframe(validation, use_container_width=True, hide_index=True)

    report_path = root / "docs" / "data_quality_report.md"

    if report_path.exists():

        st.subheader("Data Quality Report")

        st.markdown(report_path.read_text(encoding="utf-8-sig"))


st.divider()

st.caption(
    "Bundesliga Match Intelligence | Football Analytics Capstone Project"
)    
if page == "Match Prediction":
    render_prediction_page()