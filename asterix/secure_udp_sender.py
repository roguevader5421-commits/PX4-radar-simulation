import sys
import socket
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from asterix.security import create_secure_packet
from asterix.cat048 import encode_cat048
from asterix.cat062 import encode_cat062

HOST = "127.0.0.1"
PORT = 50051


def main():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sequence = 1

    print("SECURE ASTERIX UDP SENDER")
    print("-------------------------")
    print(f"Destination: {HOST}:{PORT}")
    print("Authentication: HMAC-SHA256\n")

    try:
        reports = [
            ("CAT048", encode_cat048(250.0, 45.0)),
            ("CAT062", encode_cat062({
                "track_id": "TRK-001",
                "range": 250.0,
                "bearing": 45.0,
                "radial_velocity": -2.0,
                "confirmed": True,
                "status": "CONFIRMED"
            }))
        ]

        for category_name, payload in reports:
            packet = create_secure_packet(payload, sequence)
            sock.sendto(packet, (HOST, PORT))

            print(
                f"Sent {category_name} | "
                f"Sequence {sequence} | "
                f"{len(packet)} bytes | HMAC attached"
            )

            sequence += 1
            time.sleep(0.5)

    finally:
        sock.close()

    print("\nSecure transmission completed.")


if __name__ == "__main__":
    main()
