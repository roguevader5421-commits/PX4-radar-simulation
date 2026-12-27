import socket
import time
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from asterix.security import create_secure_packet
from asterix.cat048 import encode_cat048

DESTINATION = ("127.0.0.1", 50051)

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

sequence = 61
payload = encode_cat048(250.0, 45.0)

print("\nCOMMUNICATION FAULT TEST")
print("========================")
print("Destination:", DESTINATION)


def transmit(label, packet):
    sock.sendto(packet, DESTINATION)
    print("[SENT]", label)


# TEST 1: Normal transmission
print("\nTEST 1: NORMAL TRANSMISSION")

packet_61 = create_secure_packet(payload, sequence)
transmit("Valid packet, sequence 61", packet_61)
time.sleep(1)


# TEST 2: Simulated packet loss
print("\nTEST 2: SIMULATED PACKET LOSS")

print("[DROPPED] Sequence 62 intentionally not transmitted")
time.sleep(1)


# TEST 3: Simulated network delay
print("\nTEST 3: SIMULATED NETWORK DELAY")

packet_63 = create_secure_packet(payload, 63)

delay_seconds = 3

print(f"[DELAY] Holding sequence 63 for {delay_seconds} seconds")
time.sleep(delay_seconds)

transmit("Delayed valid packet, sequence 63", packet_63)
time.sleep(1)


# TEST 4: Message corruption
print("\nTEST 4: MESSAGE CORRUPTION")

packet_64 = bytearray(
    create_secure_packet(payload, 64)
)

packet_64[-1] ^= 1

transmit("Corrupted packet, sequence 64", bytes(packet_64))
time.sleep(1)


# TEST 5: Replay detection
print("\nTEST 5: REPLAY DETECTION")

packet_65 = create_secure_packet(payload, 65)

transmit("Original packet, sequence 65", packet_65)
time.sleep(1)

transmit("Duplicate packet, sequence 65", packet_65)
time.sleep(1)


# Final valid packet
print("\nFINAL VALIDATION")

packet_66 = create_secure_packet(payload, 66)

transmit("Valid packet, sequence 66", packet_66)

sock.close()

print("\n========================")
print("FAULT TEST TRANSMISSION COMPLETED")
