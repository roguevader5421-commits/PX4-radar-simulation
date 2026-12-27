"""
ASTERIX UDP Receiver
Receives and decodes CAT048 and CAT062 messages.
Localhost-only educational test.
"""

import socket
import sys
from pathlib import Path
from datetime import datetime, timezone

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from asterix.cat048 import decode_cat048
from asterix.cat062 import decode_cat062


HOST = "127.0.0.1"
PORT = 50050

LOG_FILE = PROJECT_ROOT / "logs" / "asterix_udp_log.csv"


def decode_message(data):

    category = data[0] if data else None

    if category == 48:
        return "CAT048", decode_cat048(data)

    if category == 62:
        return "CAT062", decode_cat062(data)

    raise ValueError(f"Unsupported ASTERIX category: {category}")


def main():

    LOG_FILE.parent.mkdir(exist_ok=True)

    print("ASTERIX UDP RECEIVER")
    print("--------------------")
    print(f"Listening on {HOST}:{PORT}")
    print("Press Ctrl+C to stop.")

    with socket.socket(
        socket.AF_INET,
        socket.SOCK_DGRAM
    ) as server:

        server.bind((HOST, PORT))
        server.settimeout(1.0)

        try:
            while True:

                try:
                    data, address = server.recvfrom(4096)
                except socket.timeout:
                    continue

                try:
                    category, decoded = decode_message(data)

                    timestamp = datetime.now(
                        timezone.utc
                    ).isoformat(timespec="seconds")

                    print(
                        f"\n[{timestamp}] {category} "
                        f"from {address[0]}"
                    )

                    for key, value in decoded.items():
                        print(f"  {key}: {value}")

                    with open(
                        LOG_FILE,
                        "a",
                        encoding="utf-8"
                    ) as file:

                        file.write(
                            f"{timestamp},{category},"
                            f"{decoded.get('track_id', '')},"
                            f"{decoded.get('range_m', '')}\n"
                        )

                except (ValueError, IndexError) as error:
                    print("Rejected message:", error)

        except KeyboardInterrupt:
            print("\nReceiver stopped.")

    print("Log file:", LOG_FILE)


if __name__ == "__main__":
    main()
