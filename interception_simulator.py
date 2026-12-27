"""
Offline educational interception scenario simulator.
No physical aircraft or equipment control.
"""

import csv
from pathlib import Path
from datetime import datetime, timezone


class InterceptionSimulator:

    def __init__(self):
        self.scenarios = []

        self.log_file = (
            Path(__file__).resolve().parent
            / "logs"
            / "interception_events.csv"
        )

        self.log_file.parent.mkdir(
            parents=True,
            exist_ok=True
        )

    def assess_track(self, track):

        required = [
            "track_id",
            "range",
            "bearing",
            "status",
            "hits"
        ]

        missing = [
            field for field in required
            if field not in track
        ]

        if missing:
            result = {
                "track_id": track.get(
                    "track_id", "UNKNOWN"
                ),
                "assessment": "INSUFFICIENT DATA",
                "reason": "Missing fields: "
                          + ", ".join(missing)
            }
        elif track["status"] != "CONFIRMED":
            result = {
                "track_id": track["track_id"],
                "assessment": "NOT ELIGIBLE",
                "reason": "Track is not confirmed"
            }
        else:
            result = {
                "track_id": track["track_id"],
                "assessment": "READY",
                "reason": "Synthetic track data available"
            }

        self._save_event({
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
            "track_id": result["track_id"],
            "event": "ASSESSMENT",
            "assessment": result["assessment"],
            "outcome": "",
            "reason": result["reason"]
        })

        return result

    def record_scenario(self, track, outcome):

        allowed_outcomes = [
            "SIMULATED SUCCESS",
            "SIMULATED FAILURE",
            "INDETERMINATE"
        ]

        if outcome not in allowed_outcomes:
            raise ValueError("Invalid simulated outcome")

        assessment = self.assess_track(track)

        if assessment["assessment"] != "READY":
            raise ValueError(
                "Scenario outcome cannot be recorded: "
                + assessment["assessment"]
            )

        scenario = {
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
            "track_id": track["track_id"],
            "assessment": assessment["assessment"],
            "reason": assessment["reason"],
            "outcome": outcome
        }

        self.scenarios.append(scenario)

        self._save_event({
            "timestamp": scenario["timestamp"],
            "track_id": scenario["track_id"],
            "event": "SCENARIO OUTCOME",
            "assessment": scenario["assessment"],
            "outcome": scenario["outcome"],
            "reason": scenario["reason"]
        })

        return scenario

    def _save_event(self, event):

        file_exists = self.log_file.exists()

        with self.log_file.open(
            "a",
            newline=""
        ) as file:

            fields = [
                "timestamp",
                "track_id",
                "event",
                "assessment",
                "outcome",
                "reason"
            ]

            writer = csv.DictWriter(
                file,
                fieldnames=fields
            )

            if not file_exists or self.log_file.stat().st_size == 0:
                writer.writeheader()

            writer.writerow(event)

    def get_scenarios(self):
        return list(self.scenarios)
