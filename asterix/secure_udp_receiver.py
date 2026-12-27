import sys
import socket
import struct
import json
import os
from pathlib import Path
from datetime import datetime, timezone

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from asterix.security import (
    verify_secure_packet,
    ReplayGuard,
    SecurityError
)
from asterix.cat048 import decode_cat048
from asterix.cat062 import decode_cat062

HOST = "127.0.0.1"
PORT = 50051
BUFFER_SIZE = 65535

STATUS_FILE = PROJECT_ROOT / "logs" / "security_status.json"


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def main():
    STATUS_FILE.parent.mkdir(parents=True, exist_ok=True)

    stats = {
        "receiver_running": True,
        "last_update": timestamp(),
        "authenticated": 0,
        "hmac_failures": 0,
        "replay_rejected": 0,
        "cat048_decoded": 0,
        "cat062_decoded": 0,
        "invalid_asterix": 0,
        "unknown_category": 0
    }

    def save_status():
        stats["last_update"] = timestamp()

        temporary_file = STATUS_FILE.with_suffix(".tmp")

        with open(temporary_file, "w") as file:
            json.dump(stats, file, indent=2)

        os.replace(temporary_file, STATUS_FILE)

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((HOST, PORT))
    sock.settimeout(1.0)

    replay_guard = ReplayGuard()

    print("SECURE ASTERIX UDP RECEIVER")
    print("---------------------------")
    print(f"Listening on {HOST}:{PORT}")
    print("HMAC-SHA256 verification enabled.")
    print("Security statistics:", STATUS_FILE)
    print("Press Ctrl+C to stop.\n")

    save_status()

    try:
        while True:
            try:
                packet, address = sock.recvfrom(BUFFER_SIZE)
            except socket.timeout:
                save_status()
                continue

            current_time = timestamp()

            try:
                result = verify_secure_packet(packet)
                sequence = result["sequence_number"]

                if not replay_guard.accept(sequence):
                    stats["replay_rejected"] += 1
                    print(
                        f"[{current_time}] REJECTED: "
                        f"replay/old sequence {sequence}"
                    )
                    save_status()
                    continue

                payload = result["payload"]

                if not payload:
                    stats["invalid_asterix"] += 1
                    print(f"[{current_time}] REJECTED: empty payload")
                    save_status()
                    continue

                category = payload[0]

                print(f"\n[{current_time}] AUTHENTICATED from {address}")
                print(f"Sequence: {sequence}")
                print(f"Category: {category}")
                print("HMAC: VALID")

                stats["authenticated"] += 1

                try:
                    if category == 48:
                        decoded = decode_cat048(payload)
                        stats["cat048_decoded"] += 1
                        print("CAT048:", decoded)

                    elif category == 62:
                        decoded = decode_cat062(payload)
                        stats["cat062_decoded"] += 1
                        print("CAT062:", decoded)

                    else:
                        stats["unknown_category"] += 1
                        print("Unknown ASTERIX category.")

                except (ValueError, IndexError, struct.error) as error:
                    stats["invalid_asterix"] += 1
                    print("INVALID ASTERIX DATA:", error)

            except SecurityError as error:
                stats["hmac_failures"] += 1
                print(f"[{current_time}] REJECTED: {error}")

            save_status()

    except KeyboardInterrupt:
        print("\nSecure receiver stopped.")

    finally:
        stats["receiver_running"] = False
        save_status()
        sock.close()


if __name__ == "__main__":
    main()
