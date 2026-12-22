import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
RAW_DIR = BASE_DIR / "data" / "raw"

file = RAW_DIR / "bl1_2024.json"

with file.open(encoding="utf-8") as f:
    matches = json.load(f)

lines = []

lines.append("FULL MATCH OBJECT")
lines.append("=" * 60)
lines.append(json.dumps(matches[0], indent=2, ensure_ascii=False))

lines.append("\nRESULT TYPE INSPECTION")
lines.append("=" * 60)

for match in matches[:3]:
    lines.append(f"\nMatch ID: {match['matchID']}")

    for result in match.get("matchResults", []):
        lines.append(
            f"Type ID: {result.get('resultTypeID')} | "
            f"Name: {result.get('resultName')} | "
            f"Score: {result.get('pointsTeam1')}-"
            f"{result.get('pointsTeam2')}"
        )

report = "\n".join(lines)

output = BASE_DIR / "docs" / "api_inspection.txt"
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(report, encoding="utf-8")

print(report)
print("\nInspection report saved successfully.")