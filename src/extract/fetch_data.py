import json
import time
from pathlib import Path

import requests

BASE_URL = "https://api.openligadb.de"
BASE_DIR = Path(__file__).resolve().parents[2]
RAW_DIR = BASE_DIR / "data" / "raw"

RAW_DIR.mkdir(parents=True, exist_ok=True)


def get_data(endpoint):
    for attempt in range(3):
        try:
            response = requests.get(
                f"{BASE_URL}/{endpoint}",
                timeout=60
            )
            response.raise_for_status()
            return response.json()

        except (requests.RequestException, ValueError) as error:
            print(f"Attempt {attempt + 1}: {error}")

        finally:
            time.sleep(1)

    return None


def extract_all():
    total_matches = 0
    saved_files = 0
    issues = []

    for league in ["bl1", "bl2"]:
        for season in range(2010, 2026):

            target = RAW_DIR / f"{league}_{season}.json"

            if target.exists():
                matches = json.loads(
                    target.read_text(encoding="utf-8")
                )
            else:
                matches = get_data(
                    f"getmatchdata/{league}/{season}"
                )

                if not isinstance(matches, list) or not matches:
                    issues.append(f"{league} {season}: download failed")
                    continue

                target.write_text(
                    json.dumps(matches, indent=2, ensure_ascii=False),
                    encoding="utf-8"
                )

            finished = sum(
                m.get("matchIsFinished") is True
                for m in matches
            )

            complete = len(matches) == 306 and finished == 306

            print(
                f"{league} | {season}/{season + 1} | "
                f"Matches: {len(matches)} | "
                f"Finished: {finished} | "
                f"{'COMPLETE' if complete else 'INCOMPLETE'}"
            )

            if not complete:
                issues.append(
                    f"{league} {season}: incomplete season"
                )

            total_matches += len(matches)
            saved_files += 1

    print("\n" + "=" * 45)
    print("EXTRACTION SUMMARY")
    print("=" * 45)
    print(f"Raw files available: {saved_files}/32")
    print(f"Total matches: {total_matches}")
    print("Expected matches: 9792")

    print("\nDATA ISSUES:")
    if issues:
        for issue in issues:
            print(issue)
    else:
        print("No completeness issues found.")


if __name__ == "__main__":
    extract_all()