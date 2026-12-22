
from pathlib import Path
from collections import defaultdict, deque
import json
import joblib
import numpy as np
import pandas as pd

from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    log_loss
)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "analytics" / "vw_match_details.csv"
MODELS = ROOT / "models"
MODELS.mkdir(exist_ok=True)

print("Loading historical match data...")

df = pd.read_csv(DATA, encoding="utf-8-sig")

df["kickoff_utc"] = pd.to_datetime(
    df["kickoff_utc"], errors="coerce", utc=True
)

for col in ["home_goals_ft", "away_goals_ft"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")

df = df.dropna(subset=[
    "kickoff_utc",
    "home_team",
    "away_team",
    "home_goals_ft",
    "away_goals_ft",
    "league_shortcut"
])

df = df[
    (df["home_goals_ft"] >= 0) &
    (df["away_goals_ft"] >= 0)
]

df = df.drop_duplicates("match_id")
df = df.sort_values("kickoff_utc").reset_index(drop=True)

history = defaultdict(lambda: deque(maxlen=5))

FEATURES = [
    "home_avg_points",
    "home_avg_goals",
    "home_avg_conceded",
    "home_win_rate",
    "away_avg_points",
    "away_avg_goals",
    "away_avg_conceded",
    "away_win_rate",
    "points_difference",
    "attack_difference",
    "defence_difference"
]


def team_stats(key):
    records = history[key]

    if not records:
        return [1.0, 1.3, 1.3, 0.33]

    arr = np.array(records, dtype=float)
    return arr.mean(axis=0).tolist()


def build_features(home, away):
    return home + away + [
        home[0] - away[0],
        home[1] - away[1],
        away[2] - home[2]
    ]


rows = []

print("Generating historical performance features...")

for kickoff, group in df.groupby("kickoff_utc", sort=True):

    updates = []

    for _, match in group.iterrows():

        league = match["league_shortcut"]

        home_key = (league, match["home_team"])
        away_key = (league, match["away_team"])

        home = team_stats(home_key)
        away = team_stats(away_key)

        hg = int(match["home_goals_ft"])
        ag = int(match["away_goals_ft"])

        if hg > ag:
            outcome = "Home Win"
            hp, ap = 3, 0

        elif hg < ag:
            outcome = "Away Win"
            hp, ap = 0, 3

        else:
            outcome = "Draw"
            hp, ap = 1, 1

        features = build_features(home, away)

        rows.append(
            features + [outcome, kickoff]
        )

        updates.append(
            (home_key, [hp, hg, ag, int(hp == 3)])
        )

        updates.append(
            (away_key, [ap, ag, hg, int(ap == 3)])
        )

    for key, record in updates:
        history[key].append(record)


dataset = pd.DataFrame(
    rows,
    columns=FEATURES + ["outcome", "kickoff"]
)

if len(dataset) < 100:
    raise ValueError("Insufficient historical matches.")

X = dataset[FEATURES]
y = dataset["outcome"]

# Chronological split prevents future data leakage
split = int(len(dataset) * 0.80)
cutoff = dataset.iloc[split]["kickoff"]

train_mask = dataset["kickoff"] < cutoff
test_mask = ~train_mask

X_train = X.loc[train_mask]
X_test = X.loc[test_mask]
y_train = y.loc[train_mask]
y_test = y.loc[test_mask]

print("Training Random Forest model...")

model = RandomForestClassifier(
    n_estimators=300,
    max_depth=8,
    min_samples_leaf=15,
    random_state=42,
    n_jobs=-1
)

model.fit(X_train, y_train)

predictions = model.predict(X_test)
probabilities = model.predict_proba(X_test)

accuracy = accuracy_score(y_test, predictions)

baseline = y_test.eq(
    y_train.mode().iloc[0]
).mean()

report = classification_report(
    y_test,
    predictions,
    output_dict=True,
    zero_division=0
)

matrix = confusion_matrix(
    y_test,
    predictions,
    labels=model.classes_
)

metrics = {
    "model": "Random Forest Classifier",
    "total_matches": int(len(dataset)),
    "training_matches": int(len(X_train)),
    "testing_matches": int(len(X_test)),
    "accuracy": float(accuracy),
    "baseline_accuracy": float(baseline),
    "log_loss": float(log_loss(
        y_test,
        probabilities,
        labels=model.classes_
    )),
    "classes": model.classes_.tolist(),
    "confusion_matrix": matrix.tolist(),
    "classification_report": report
}

importance = pd.DataFrame({
    "feature": FEATURES,
    "importance": model.feature_importances_
}).sort_values("importance", ascending=False)

importance.to_csv(
    MODELS / "feature_importance.csv",
    index=False
)

# Retrain on all historical data for future predictions
model.fit(X, y)

joblib.dump(
    model,
    MODELS / "match_prediction_model.pkl"
)

joblib.dump(
    FEATURES,
    MODELS / "model_features.pkl"
)

latest_stats = []

for league, team in list(history.keys()):

    stats = team_stats((league, team))

    latest_stats.append({
        "league_shortcut": league,
        "team_name": team,
        "avg_points": stats[0],
        "avg_goals": stats[1],
        "avg_conceded": stats[2],
        "win_rate": stats[3]
    })

pd.DataFrame(latest_stats).to_csv(
    MODELS / "latest_team_stats.csv",
    index=False
)

with open(
    MODELS / "model_metrics.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(metrics, file, indent=4)

print("\n" + "=" * 50)
print("MODEL TRAINING COMPLETED")
print("=" * 50)

print(f"Total matches: {len(dataset):,}")
print(f"Training matches: {len(X_train):,}")
print(f"Testing matches: {len(X_test):,}")
print(f"Model accuracy: {accuracy:.2%}")
print(f"Baseline accuracy: {baseline:.2%}")

print("\nClassification Report:")
print(classification_report(
    y_test,
    predictions,
    zero_division=0
))

print("\nModel files saved successfully!")
print(f"Location: {MODELS}")
