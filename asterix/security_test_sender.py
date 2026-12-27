import socket
import time
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from asterix.security import create_secure_packet, DEMO_KEY
from asterix.cat048 import encode_cat048

DESTINATION = ("127.0.0.1", 50051)

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
payload = encode_cat048(250.0, 45.0)

def send_test(label, packet):
    sock.sendto(packet, DESTINATION)
    print(f"Sent: {label}")
    time.sleep(0.5)

print("\nSECURE UDP SECURITY TEST")
print("Destination:", DESTINATION)
print("-" * 40)

# 1. Valid packet
send_test(
    "Valid packet, sequence 3",
    create_secure_packet(payload, 3)
)

# 2. Duplicate sequence number
send_test(
    "Duplicate packet, sequence 3",
    create_secure_packet(payload, 3)
)

# 3. Older sequence number
send_test(
    "Old packet, sequence 2",
    create_secure_packet(payload, 2)
)

# 4. Tampered packet
tampered = bytearray(create_secure_packet(payload, 4))
tampered[-1] ^= 1
send_test("Tampered packet, sequence 4", bytes(tampered))

# 5. Wrong authentication key
wrong_key_packet = create_secure_packet(
    payload,
    5,
    key=b"incorrect-test-key"
)
send_test("Wrong-key packet, sequence 5", wrong_key_packet)

# 6. Valid packet after rejected packets
send_test(
    "Valid packet, sequence 6",
    create_secure_packet(payload, 6)
)

sock.close()
print("-" * 40)
print("Security test transmission completed.")
