"""
ASTERIX UDP Sender
Generates simulated CAT048 and CAT062 reports
and sends them over localhost UDP.
"""

import socket
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from asterix.cat048 import encode_cat048
from asterix.cat062 import encode_cat062


HOST = "127.0.0.1"
PORT = 50050


def main():

    # Synthetic CAT048 radar report.
    cat048_message = encode_cat048(
        range_m=250.0,
        bearing_deg=45.0
    )

    # Synthetic CAT062 system track report.
    sample_track = {
        "track_id": "TRK-001",
        "range": 250.0,
        "bearing": 45.0,
        "radial_velocity": -2.0,
        "confirmed": True,
        "status": "CONFIRMED"
    }

    cat062_message = encode_cat062(sample_track)

    messages = [
        ("CAT048", cat048_message),
        ("CAT062", cat062_message)
    ]

    print("\nASTERIX UDP SENDER")
    print("------------------")

    with socket.socket(
        socket.AF_INET,
        socket.SOCK_DGRAM
    ) as sender:

        for category, message in messages:

            sender.sendto(
                message,
                (HOST, PORT)
            )

            print(
                f"Sent {category}: "
                f"{len(message)} bytes"
            )

            time.sleep(0.5)

    print("Transmission test completed.")


if __name__ == "__main__":
    main()
