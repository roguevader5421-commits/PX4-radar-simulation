import hashlib
import hmac
import struct

MAGIC = b"RSEC"
VERSION = 1

# Educational demonstration key.
# Do not use this fixed key in a production system.
DEMO_KEY = b"RadarSimulation-Demo-Key-2026"

# Header: magic (4 bytes), version (1 byte),
# sequence number (8 bytes), payload length (2 bytes).
HEADER_FORMAT = "!4sBQH"
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)
TAG_SIZE = hashlib.sha256().digest_size
MAX_PAYLOAD_SIZE = 65535


class SecurityError(Exception):
    """Raised when an authenticated packet is invalid."""
    pass


def create_secure_packet(payload, sequence_number, key=DEMO_KEY):
    if not isinstance(payload, bytes):
        raise TypeError("Payload must be bytes")

    if not 0 <= sequence_number <= 0xFFFFFFFFFFFFFFFF:
        raise ValueError("Invalid sequence number")

    if len(payload) > MAX_PAYLOAD_SIZE:
        raise ValueError("Payload is too large")

    header = struct.pack(
        HEADER_FORMAT,
        MAGIC,
        VERSION,
        sequence_number,
        len(payload)
    )

    authenticated_data = header + payload

    tag = hmac.new(
        key,
        authenticated_data,
        hashlib.sha256
    ).digest()

    return authenticated_data + tag


def verify_secure_packet(packet, key=DEMO_KEY):
    if len(packet) < HEADER_SIZE + TAG_SIZE:
        raise SecurityError("Packet is too short")

    header = packet[:HEADER_SIZE]

    magic, version, sequence_number, payload_length = (
        struct.unpack(HEADER_FORMAT, header)
    )

    if magic != MAGIC:
        raise SecurityError("Invalid packet identifier")

    if version != VERSION:
        raise SecurityError("Unsupported packet version")

    expected_length = HEADER_SIZE + payload_length + TAG_SIZE

    if len(packet) != expected_length:
        raise SecurityError("Invalid packet length")

    authenticated_data = packet[:-TAG_SIZE]
    received_tag = packet[-TAG_SIZE:]

    expected_tag = hmac.new(
        key,
        authenticated_data,
        hashlib.sha256
    ).digest()

    if not hmac.compare_digest(received_tag, expected_tag):
        raise SecurityError("HMAC verification failed")

    payload = packet[HEADER_SIZE:-TAG_SIZE]

    return {
        "sequence_number": sequence_number,
        "payload": payload,
        "authenticated": True
    }


class ReplayGuard:
    """Reject duplicate or older sequence numbers."""

    def __init__(self):
        self.highest_sequence = -1

    def accept(self, sequence_number):
        if sequence_number <= self.highest_sequence:
            return False

        self.highest_sequence = sequence_number
        return True
