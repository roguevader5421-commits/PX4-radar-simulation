import socket
import time
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from radar_engine import SyntheticRadar
from target_tracker import targets
from target_tracker_engine import MultiTargetTracker
from asterix.cat048 import encode_cat048
from asterix.cat062 import encode_cat062

DESTINATION = ("127.0.0.1", 50050)
SCAN_COUNT = 2
SCAN_INTERVAL = 1.0
ASSOCIATION_TOLERANCE_M = 40.0


def main():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    radar = SyntheticRadar()
    tracker = MultiTargetTracker()

    cat048_count = 0
    cat062_count = 0

    print("LIVE RADAR ASTERIX UDP SENDER")
    print("-----------------------------")
    print(f"Destination: {DESTINATION[0]}:{DESTINATION[1]}")
    print(f"Radar scans: {SCAN_COUNT}\n")

    try:
        for scan_number in range(SCAN_COUNT):

            # Update targets and add their simulated radial velocities
            target_states = []

            for target in targets:
                state = target.update()
                state["radial_velocity"] = (
                    target.speed * target.direction
                )
                target_states.append(state)

            # Run the synthetic radar
            result = radar.process_scan(target_states)
            detections = result["detections"]

            print(f"RADAR SCAN {scan_number + 1}")
            print(f"Radar detections: {len(detections)}")

            tracker_detections = []

            for detection in detections:

                nearest_target = min(
                    target_states,
                    key=lambda target: abs(
                        target["range"] - detection["range_m"]
                    )
                )

                difference = abs(
                    nearest_target["range"] - detection["range_m"]
                )

                if difference > ASSOCIATION_TOLERANCE_M:
                    continue

                # Send CAT048 detection report
                message = encode_cat048(
                    range_m=detection["range_m"],
                    bearing_deg=nearest_target["bearing"]
                )

                sock.sendto(message, DESTINATION)
                cat048_count += 1

                print(
                    f"  CAT048 sent: "
                    f"{nearest_target['name']} | "
                    f"{detection['range_m']:.1f} m | "
                    f"{nearest_target['bearing']:.1f} deg"
                )

                tracker_detections.append({
                    "name": nearest_target["name"],
                    "range": detection["range_m"],
                    "bearing": nearest_target["bearing"],
                    "velocity": detection["radial_velocity_mps"]
                })

            # Update the multi-target tracker
            tracker.update(
                tracker_detections,
                timestamp=time.monotonic()
            )

            # Send CAT062 reports for confirmed tracks
            for track in tracker.get_tracks():

                if not track["confirmed"]:
                    continue

                message = encode_cat062(track)
                sock.sendto(message, DESTINATION)
                cat062_count += 1

                print(
                    f"  CAT062 sent: {track['track_id']} | "
                    f"{track['range']:.1f} m | "
                    f"{track['status']}"
                )

            print()
            time.sleep(SCAN_INTERVAL)

    except KeyboardInterrupt:
        print("\nSender stopped.")

    finally:
        sock.close()

    print("TRANSMISSION SUMMARY")
    print("--------------------")
    print(f"CAT048 reports sent: {cat048_count}")
    print(f"CAT062 reports sent: {cat062_count}")
    print("Sender finished.")


if __name__ == "__main__":
    main()
