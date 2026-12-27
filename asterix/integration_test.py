"""
ASTERIX integration test.

Synthetic radar -> CAT048 -> Multi-target tracker
                -> CAT062

All targets and messages are simulated.
"""

import time
import sys
from pathlib import Path

# Add the project root to Python's import path.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from radar_engine import SyntheticRadar
from target_tracker import targets
from target_tracker_engine import MultiTargetTracker

from asterix.cat048 import encode_cat048, decode_cat048
from asterix.cat062 import encode_cat062, decode_cat062


def generate_target_states():
    states = []

    for target in targets:
        position = target.update()

        states.append({
            "name": position["name"],
            "range": position["range"],
            "bearing": position["bearing"],
            "radial_velocity": (
                target.speed * target.direction
            )
        })

    return states


def associate_detections(detections, target_states):
    associated = []
    used_targets = set()

    for detection in detections:
        best_target = None
        best_error = float("inf")

        for index, target in enumerate(target_states):
            if index in used_targets:
                continue

            error = abs(
                detection["range_m"] - target["range"]
            )

            if error < best_error:
                best_error = error
                best_target = (index, target)

        if best_target is None or best_error > 40:
            continue

        index, target = best_target
        used_targets.add(index)

        associated.append({
            "name": target["name"],
            "range": detection["range_m"],
            "bearing": target["bearing"],
            "velocity": detection["radial_velocity_mps"]
        })

    return associated


def main():
    print("\nASTERIX RADAR INTEGRATION TEST")
    print("=" * 55)

    radar = SyntheticRadar()
    tracker = MultiTargetTracker()

    cat048_count = 0
    cat062_count = 0

    for scan_number in range(1, 3):
        print(f"\nRADAR SCAN {scan_number}")
        print("-" * 55)

        target_states = generate_target_states()

        radar_results = radar.process_scan(target_states)

        detections = associate_detections(
            radar_results["detections"],
            target_states
        )

        print("Associated detections:", len(detections))

        # Encode and decode CAT048 reports.
        for detection in detections:
            message = encode_cat048(
                range_m=detection["range"],
                bearing_deg=detection["bearing"]
            )

            decoded = decode_cat048(message)

            assert decoded["category"] == 48
            assert decoded["simulated"]

            cat048_count += 1

            print(
                f'CAT048 | {detection["name"]} | '
                f'{decoded["range_m"]:.1f} m | '
                f'{decoded["bearing_deg"]:.1f} deg'
            )

        # Update the actual multi-target tracker.
        tracks = tracker.update(
            detections,
            timestamp=time.monotonic()
        )

        # Encode confirmed tracks as CAT062.
        for track in tracks:
            if not track["confirmed"]:
                continue

            message = encode_cat062(track)
            decoded = decode_cat062(message)

            assert decoded["category"] == 62
            assert decoded["simulated"]
            assert decoded["track_id"] == track["track_id"]

            cat062_count += 1

            print(
                f'CAT062 | {decoded["track_id"]} | '
                f'Range {track["range"]:.1f} m | '
                f'Status {track["status"]}'
            )

    print("\nINTEGRATION SUMMARY")
    print("=" * 55)
    print("CAT048 reports:", cat048_count)
    print("CAT062 reports:", cat062_count)

    if cat048_count == 0:
        raise RuntimeError("No CAT048 reports were generated.")

    if cat062_count == 0:
        raise RuntimeError("No CAT062 reports were generated.")

    print("ASTERIX integration test completed successfully.")


if __name__ == "__main__":
    main()
