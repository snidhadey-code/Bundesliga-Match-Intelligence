import json
from pathlib import Path
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

BASE_DIR = Path(__file__).resolve().parents[2]
RAW_DIR = BASE_DIR / "data" / "raw"
OUTPUT = BASE_DIR / "data" / "processed"


def utc_date(value, source_utc=False):
    if not value:
        return None

    dt = datetime.fromisoformat(
        value.replace("Z", "+00:00")
    )

    if dt.tzinfo is None:
        dt = dt.replace(
            tzinfo=timezone.utc if source_utc
            else ZoneInfo("Europe/Berlin")
        )

    return dt.astimezone(timezone.utc).isoformat()


def get_score(match, result_type):
    results = match.get("matchResults") or []

    half_names = (
        "halbzeit",
        "halbzeitergebnis",
        "half time",
        "half-time"
    )

    final_names = (
        "endergebnis",
        "endstand",
        "full time",
        "full-time",
        "final result"
    )

    names = half_names if result_type == 1 else final_names

    for result in results:
        name = (
            result.get("resultName") or ""
        ).strip().lower()

        if name in names:
            return (
                result.get("pointsTeam1"),
                result.get("pointsTeam2")
            )

    for result in results:
        name = (
            result.get("resultName") or ""
        ).strip().lower()

        opposite = (
            final_names if result_type == 1
            else half_names
        )

        if (
            result.get("resultTypeID") == result_type
            and name not in opposite
        ):
            return (
                result.get("pointsTeam1"),
                result.get("pointsTeam2")
            )

    return None, None


def transform_all():
    leagues = {}
    teams = {}
    venues = {}
    matches = {}
    goals = {}
    issues = []

    files = sorted(
        RAW_DIR.glob("bl*_*.json"),
        key=lambda p: (
            int(p.stem.split("_")[1]),
            p.name
        )
    )

    if not files:
        raise FileNotFoundError(
            "No raw Bundesliga JSON files found."
        )

    print(f"Raw files found: {len(files)}")

    for file in files:
        league, season = file.stem.split("_")
        season = int(season)

        records = json.loads(
            file.read_text(encoding="utf-8")
        )

        finished = sum(
            m.get("matchIsFinished") is True
            for m in records
        )

        if len(records) != 306 or finished != 306:
            issues.append(
                f"{league} {season}: "
                f"{len(records)} matches, "
                f"{finished} finished"
            )

        for m in records:
            mid = m["matchID"]

            leagues[league] = {
                "league_shortcut": league,
                "league_name": m.get("leagueName"),
                "tier": 1 if league == "bl1" else 2
            }

            for t in [m["team1"], m["team2"]]:
                tid = t["teamId"]

                teams[tid] = {
                    "team_id": tid,
                    "team_name": t["teamName"],
                    "short_name": t.get("shortName"),
                    "icon_url": t.get("teamIconUrl")
                }

            location = m.get("location") or {}
            venue_id = location.get("locationID")

            if venue_id:
                venues[venue_id] = {
                    "venue_id": venue_id,
                    "city": location.get(
                        "locationCity"
                    ),
                    "stadium": location.get(
                        "locationStadium"
                    )
                }
            else:
                venue_id = None

            ht_home, ht_away = get_score(m, 1)
            ft_home, ft_away = get_score(m, 2)

            if m.get("matchIsFinished") and (
                ft_home is None or ft_away is None
            ):
                issues.append(
                    f"Match {mid}: missing final score"
                )

            if mid in matches:
                issues.append(
                    f"Duplicate match ID: {mid}"
                )

            kickoff = m.get("matchDateTimeUTC")

            if kickoff:
                kickoff_utc = utc_date(
                    kickoff, source_utc=True
                )
            else:
                kickoff_utc = utc_date(
                    m.get("matchDateTime")
                )

            matches[mid] = {
                "match_id": mid,
                "league_shortcut": league,
                "season_start_year": season,
                "matchday": m["group"]["groupOrderID"],
                "kickoff_utc": kickoff_utc,
                "home_team_id": m["team1"]["teamId"],
                "away_team_id": m["team2"]["teamId"],
                "home_goals_ht": ht_home,
                "away_goals_ht": ht_away,
                "home_goals_ft": ft_home,
                "away_goals_ft": ft_away,
                "is_finished": m["matchIsFinished"],
                "attendance": m.get("numberOfViewers"),
                "venue_id": venue_id,
                "last_update_utc": utc_date(
                    m.get("lastUpdateDateTime")
                )
            }

            for g in m.get("goals") or []:
                gid = g["goalID"]

                if gid in goals:
                    issues.append(
                        f"Duplicate goal ID: {gid}"
                    )

                goals[gid] = {
                    "goal_id": gid,
                    "match_id": mid,
                    "minute": g.get("matchMinute"),
                    "scorer_id": g.get("goalGetterID"),
                    "scorer_name": g.get("goalGetterName"),
                    "score_home_after": g.get("scoreTeam1"),
                    "score_away_after": g.get("scoreTeam2"),
                    "is_penalty": bool(
                        g.get("isPenalty")
                    ),
                    "is_own_goal": bool(
                        g.get("isOwnGoal")
                    ),
                    "is_overtime": bool(
                        g.get("isOvertime")
                    )
                }

    datasets = {
        "dim_league": list(leagues.values()),
        "dim_team": list(teams.values()),
        "dim_venue": list(venues.values()),
        "fact_match": list(matches.values()),
        "fact_goal": list(goals.values())
    }

    OUTPUT.mkdir(parents=True, exist_ok=True)

    print("\nTRANSFORMATION SUMMARY")
    print("=" * 40)

    for name, rows in datasets.items():
        path = OUTPUT / f"{name}.json"

        path.write_text(
            json.dumps(
                rows,
                indent=2,
                ensure_ascii=False
            ),
            encoding="utf-8"
        )

        print(f"{name}: {len(rows)} rows")

    report = (
        BASE_DIR / "docs" /
        "transformation_issues.txt"
    )

    report.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    report.write_text(
        "\n".join(issues)
        if issues else "No issues found.",
        encoding="utf-8"
    )

    print("=" * 40)
    print(f"Data issues recorded: {len(issues)}")
    print("Transformation completed successfully!")


if __name__ == "__main__":
    transform_all()