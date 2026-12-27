import socket
import time
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from radar_engine import SyntheticRadar, RadarConfig
from target_tracker import targets
from target_tracker_engine import MultiTargetTracker
from asterix.cat048 import encode_cat048
from asterix.cat062 import encode_cat062
from asterix.security import create_secure_packet

DESTINATION = ("127.0.0.1", 50051)
SCAN_COUNT = 5
SCAN_INTERVAL = 1.0

radar = SyntheticRadar(RadarConfig())
tracker = MultiTargetTracker()
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

# Continue after the receiver's previous highest sequence: 33.
sequence_number = 34

cat048_sent = 0
cat062_sent = 0


def send_secure(payload, category, description):
    global sequence_number

    # The ASTERIX encoder already includes its category byte.
    packet = create_secure_packet(payload, sequence_number)
    sock.sendto(packet, DESTINATION)

    print(
        f"SECURE CAT{category:03d} sent | "
        f"Sequence {sequence_number} | {description}"
    )

    sequence_number += 1


print("\nSECURE LIVE RADAR ASTERIX SENDER")
print("--------------------------------")
print("Destination:", DESTINATION)
print("Authentication: HMAC-SHA256")
print("Radar scans:", SCAN_COUNT)

for scan_number in range(1, SCAN_COUNT + 1):
    print(f"\nRADAR SCAN {scan_number}")

    target_states = []

    for target in targets:
        state = target.update()
        state["radial_velocity"] = target.speed * target.direction
        target_states.append(state)

    radar_result = radar.process_scan(target_states)
    detections = radar_result["detections"]

    print("Radar detections:", len(detections))

    tracker_detections = []

    for detection in detections:
        matched_target = min(
            target_states,
            key=lambda item: abs(item["range"] - detection["range_m"])
        )

        if abs(matched_target["range"] - detection["range_m"]) > 40:
            continue

        cat048_message = encode_cat048(
            detection["range_m"],
            matched_target["bearing"]
        )

        send_secure(
            cat048_message,
            48,
            f"{matched_target['name']} | "
            f"{detection['range_m']:.1f} m"
        )
        cat048_sent += 1

        tracker_detections.append({
            "name": matched_target["name"],
            "range": detection["range_m"],
            "bearing": matched_target["bearing"],
            "velocity": detection["radial_velocity_mps"]
        })

    tracks = tracker.update(tracker_detections)

    for track in tracks:
        if not track["confirmed"]:
            continue

        cat062_message = encode_cat062(track)

        send_secure(
            cat062_message,
            62,
            f"{track['track_id']} | {track['status']}"
        )
        cat062_sent += 1

    time.sleep(SCAN_INTERVAL)

sock.close()

print("\n--------------------------------")
print("SECURE RADAR TRANSMISSION SUMMARY")
print("CAT048 reports sent:", cat048_sent)
print("CAT062 reports sent:", cat062_sent)
print("Total authenticated packets:", cat048_sent + cat062_sent)
print("Sender finished.")
