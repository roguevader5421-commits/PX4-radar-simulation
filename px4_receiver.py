
from pymavlink import mavutil
import time

# PX4 SITL telemetry listener
CONNECTION = "udpin:0.0.0.0:14601"

print("Connecting to PX4 SITL...")
master = mavutil.mavlink_connection(
    CONNECTION,
    source_system=255
)

heartbeat = master.wait_heartbeat(timeout=30)

if heartbeat is None:
    raise SystemExit(
        "ERROR: No PX4 heartbeat received. "
        "Check that PX4 SITL and MAVLink output are running."
    )

print("PX4 HEARTBEAT RECEIVED")
print("System ID:", master.target_system)
print("Component ID:", master.target_component)
print("-" * 55)

while True:
    msg = master.recv_match(
        type=["GLOBAL_POSITION_INT", "VFR_HUD"],
        blocking=True,
        timeout=5
    )

    if msg is None:
        print("Waiting for telemetry...")
        continue

    if msg.get_type() == "GLOBAL_POSITION_INT":
        latitude = msg.lat / 1e7
        longitude = msg.lon / 1e7
        altitude = msg.relative_alt / 1000.0
        heading = msg.hdg / 100.0

        print(
            f"LAT: {latitude:.7f} | "
            f"LON: {longitude:.7f} | "
            f"ALT: {altitude:.2f} m | "
            f"HDG: {heading:.1f} deg"
        )

    elif msg.get_type() == "VFR_HUD":
        print(
            f"SPEED: {msg.groundspeed:.2f} m/s | "
            f"CLIMB: {msg.climb:.2f} m/s"
        )
