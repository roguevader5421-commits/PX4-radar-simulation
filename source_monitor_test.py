EXPECTED_PX4_SYSTEM_ID = 1

trusted_telemetry = {
    "latitude": 47.3979712,
    "longitude": 8.5461638
}

unexpected_sources = []

class SyntheticMessage:
    def __init__(self, system_id, message_type, lat=0, lon=0):
        self.system_id = system_id
        self.message_type = message_type
        self.lat = lat
        self.lon = lon

    def get_srcSystem(self):
        return self.system_id

    def get_type(self):
        return self.message_type


def process_message(msg):
    if msg.get_type() not in (
        "GLOBAL_POSITION_INT",
        "VFR_HUD"
    ):
        return "IGNORED"

    if msg.get_srcSystem() != EXPECTED_PX4_SYSTEM_ID:
        unexpected_sources.append(msg.get_srcSystem())
        return "REJECTED_UNEXPECTED_SOURCE"

    return "ACCEPTED_EXPECTED_SOURCE"


print("\nOFFLINE MAVLINK SOURCE MONITOR TEST")
print("-----------------------------------")

valid = SyntheticMessage(1, "GLOBAL_POSITION_INT")
unexpected = SyntheticMessage(42, "GLOBAL_POSITION_INT")
unrelated = SyntheticMessage(42, "HEARTBEAT")

results = [
    process_message(valid),
    process_message(unexpected),
    process_message(unrelated)
]

for result in results:
    print(result)

assert results == [
    "ACCEPTED_EXPECTED_SOURCE",
    "REJECTED_UNEXPECTED_SOURCE",
    "IGNORED"
]

assert unexpected_sources == [42]

print("\nAll offline source-monitor tests passed.")
print("Unexpected sources detected:", unexpected_sources)
