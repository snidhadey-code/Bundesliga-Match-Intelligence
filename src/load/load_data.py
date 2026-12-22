import json
import sys
from pathlib import Path

from psycopg2 import sql
from psycopg2.extras import execute_values

BASE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BASE_DIR / "src"))

from db_connection import get_connection

DATA_DIR = BASE_DIR / "data" / "processed"

TABLES = [
    ("dim_league", "league_shortcut"),
    ("dim_team", "team_id"),
    ("dim_venue", "venue_id"),
    ("fact_match", "match_id"),
    ("fact_goal", "goal_id")
]


def load_table(cursor, table, primary_key):
    path = DATA_DIR / f"{table}.json"

    rows = json.loads(
        path.read_text(encoding="utf-8")
    )

    if not rows:
        print(f"{table}: No records")
        return

    columns = list(rows[0].keys())

    values = [
        tuple(row.get(col) for col in columns)
        for row in rows
    ]

    updates = sql.SQL(", ").join(
        sql.SQL("{} = EXCLUDED.{}").format(
            sql.Identifier(col),
            sql.Identifier(col)
        )
        for col in columns
        if col != primary_key
    )

    query = sql.SQL("""
        INSERT INTO {} ({})
        VALUES %s
        ON CONFLICT ({})
        DO UPDATE SET {}
    """).format(
        sql.Identifier(table),
        sql.SQL(", ").join(
            map(sql.Identifier, columns)
        ),
        sql.Identifier(primary_key),
        updates
    )

    execute_values(
        cursor,
        query.as_string(cursor),
        values,
        page_size=1000
    )

    cursor.execute(
        sql.SQL("SELECT COUNT(*) FROM {}").format(
            sql.Identifier(table)
        )
    )

    count = cursor.fetchone()[0]

    print(
        f"{table}: {len(rows)} processed, "
        f"{count} stored"
    )


def load_all():
    conn = get_connection()

    try:
        with conn.cursor() as cursor:
            print("=" * 45)
            print("POSTGRESQL DATA LOADING")
            print("=" * 45)

            for table, primary_key in TABLES:
                load_table(
                    cursor,
                    table,
                    primary_key
                )

        conn.commit()

        print("=" * 45)
        print("All datasets loaded successfully!")

    except Exception as error:
        conn.rollback()
        print(f"Loading failed: {error}")
        print("All changes rolled back.")
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    load_all()