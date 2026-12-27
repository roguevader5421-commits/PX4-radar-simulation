import csv
import json
from pathlib import Path
from datetime import datetime, timezone

BASE = Path(__file__).resolve().parent
LOGS = BASE / "logs"

RADAR_FILE = LOGS / "radar_events.csv"
ASTERIX_FILE = LOGS / "asterix_udp_log.csv"
SECURITY_FILE = LOGS / "security_status.json"


def read_radar():
    if not RADAR_FILE.exists():
        return []

    with RADAR_FILE.open(newline="") as f:
        return list(csv.DictReader(f))


def read_asterix():
    if not ASTERIX_FILE.exists():
        return []

    # This log has no header row.
    with ASTERIX_FILE.open(newline="") as f:
        return [
            row for row in csv.reader(f)
            if len(row) >= 2
        ]


def read_security():
    if not SECURITY_FILE.exists():
        return {}

    with SECURITY_FILE.open() as f:
        return json.load(f)


def main():
    radar = read_radar()
    asterix = read_asterix()
    security = read_security()

    tracks = {
        row.get("track_id")
        for row in radar
        if row.get("event") == "NEW TRACK"
        and row.get("track_id")
    }

    cat048 = sum(row[1] == "CAT048" for row in asterix)
    cat062 = sum(row[1] == "CAT062" for row in asterix)

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "radar_historical_log": {
            "total_events": len(radar),
            "unique_new_tracks": len(tracks)
        },
        "asterix_historical_log": {
            "total_messages": len(asterix),
            "cat048_messages": cat048,
            "cat062_messages": cat062
        },
        "latest_security_receiver_session": {
            "authenticated": security.get("authenticated", 0),
            "hmac_failures": security.get("hmac_failures", 0),
            "replay_rejected": security.get("replay_rejected", 0),
            "cat048_decoded": security.get("cat048_decoded", 0),
            "cat062_decoded": security.get("cat062_decoded", 0),
            "invalid_asterix": security.get("invalid_asterix", 0),
            "unknown_category": security.get("unknown_category", 0),
            "receiver_running": security.get("receiver_running", False)
        },
        "limitations": [
            "Historical ASTERIX log totals and current receiver counters "
            "cover different measurement periods.",
            "Historical ASTERIX records do not establish HMAC status.",
            "Security counters represent the latest receiver session.",
            "The intentionally omitted packet was not transmitted."
        ]
    }

    with (LOGS / "consolidated_report.json").open("w") as f:
        json.dump(report, f, indent=2)

    with (LOGS / "consolidated_report.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Section", "Metric", "Value"])

        for section, values in report.items():
            if isinstance(values, dict):
                for metric, value in values.items():
                    writer.writerow([section, metric, value])

    print("\nCONSOLIDATED PROJECT REPORT")
    print("=" * 42)
    print("Radar events:", len(radar))
    print("Unique new tracks:", len(tracks))
    print("Historical CAT048:", cat048)
    print("Historical CAT062:", cat062)

    print("\nLATEST SECURITY SESSION")
    for key, value in report["latest_security_receiver_session"].items():
        print(f"{key}: {value}")

    print("\nReports successfully saved:")
    print(LOGS / "consolidated_report.csv")
    print(LOGS / "consolidated_report.json")


if __name__ == "__main__":
    main()
