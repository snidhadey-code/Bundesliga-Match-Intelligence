
import os
import csv
import psycopg2
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

DOCS = ROOT / "docs"
DOCS.mkdir(exist_ok=True)

CHECKS = [
    (
        "Match count reconciliation",
        "SELECT ABS(COUNT(*) - 9792) FROM fact_match",
        "ERROR"
    ),
    (
        "Goal count reconciliation",
        "SELECT ABS(COUNT(*) - 27983) FROM fact_goal",
        "ERROR"
    ),
    (
        "Duplicate match IDs",
        "SELECT COUNT(*) - COUNT(DISTINCT match_id) FROM fact_match",
        "ERROR"
    ),
    (
        "Duplicate goal IDs",
        "SELECT COUNT(*) - COUNT(DISTINCT goal_id) FROM fact_goal",
        "ERROR"
    ),
    (
        "Duplicate team IDs",
        "SELECT COUNT(*) - COUNT(DISTINCT team_id) FROM dim_team",
        "ERROR"
    ),
    (
        "Orphan goal records",
        """
        SELECT COUNT(*)
        FROM fact_goal g
        LEFT JOIN fact_match m
        ON g.match_id = m.match_id
        WHERE m.match_id IS NULL
        """,
        "ERROR"
    ),
    (
        "Missing goal minutes",
        """
        SELECT COUNT(*) FROM fact_goal
        WHERE minute IS NULL
        """,
        "WARNING"
    ),
    (
        "Invalid goal minutes",
        """
        SELECT COUNT(*) FROM fact_goal
        WHERE minute < 0 OR minute > 120
        """,
        "WARNING"
    ),
    (
        "Negative goal scores",
        """
        SELECT COUNT(*) FROM fact_goal
        WHERE score_home_after < 0
        OR score_away_after < 0
        """,
        "ERROR"
    ),
    (
        "Missing goal scores",
        """
        SELECT COUNT(*) FROM fact_goal
        WHERE score_home_after IS NULL
        OR score_away_after IS NULL
        """,
        "WARNING"
    )
]


def get_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "capstone"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD")
    )


def validate_data():
    results = []
    conn = get_connection()
    conn.autocommit = True

    try:
        with conn.cursor() as cur:

            print("=" * 65)
            print("BUNDESLIGA DATA QUALITY VALIDATION")
            print("=" * 65)

            for name, query, severity in CHECKS:

                try:
                    cur.execute(query)
                    count = cur.fetchone()[0]

                    if count == 0:
                        status = "PASS"
                    elif severity == "WARNING":
                        status = "WARNING"
                    else:
                        status = "FAIL"

                    details = ""

                except psycopg2.Error as exc:
                    count = None
                    status = "ERROR"
                    details = str(exc).strip()

                results.append({
                    "check_name": name,
                    "issue_count": count,
                    "severity": severity,
                    "status": status,
                    "details": details,
                    "checked_at": datetime.now().isoformat()
                })

                print(f"{status:8} | {name}: {count}")

                if details:
                    print(details)

    finally:
        conn.close()

    output = DOCS / "validation_results.csv"

    with output.open(
        "w", newline="", encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "check_name",
                "issue_count",
                "severity",
                "status",
                "details",
                "checked_at"
            ]
        )

        writer.writeheader()
        writer.writerows(results)

    passed = sum(r["status"] == "PASS" for r in results)
    warnings = sum(r["status"] == "WARNING" for r in results)
    failed = sum(
        r["status"] in ("FAIL", "ERROR")
        for r in results
    )

    print("=" * 65)
    print(f"Total checks: {len(results)}")
    print(f"Passed: {passed}")
    print(f"Warnings: {warnings}")
    print(f"Failed: {failed}")
    print(f"Report saved: {output}")

    if failed:
        print("Validation requires attention.")
    elif warnings:
        print("Validation completed with warnings.")
    else:
        print("All validation checks passed!")

    return failed


if __name__ == "__main__":
    raise SystemExit(1 if validate_data() else 0)
