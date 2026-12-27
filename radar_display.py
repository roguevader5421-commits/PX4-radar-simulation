
import math
import time
from collections import deque

import matplotlib
matplotlib.use("QtAgg")

import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from pymavlink import mavutil

from target_tracker import targets

MAVLINK_PORT = "udpin:0.0.0.0:14601"
RADAR_RANGE_M = 1000.0
SWEEP_SPEED = 30.0
UPDATE_MS = 100
HISTORY_SIZE = 100

HOME_LAT = 47.3979712
HOME_LON = 8.5461638

print("Connecting to PX4 SITL...")

master = mavutil.mavlink_connection(
    MAVLINK_PORT,
    source_system=255
)

if master.wait_heartbeat(timeout=30) is None:
    raise SystemExit("PX4 heartbeat not received. Check SITL.")

print("PX4 HEARTBEAT RECEIVED")
print("System ID:", master.target_system)
print("Component ID:", master.target_component)

latest = {
    "lat": HOME_LAT,
    "lon": HOME_LON,
    "alt": 0.0,
    "heading": 0.0,
    "speed": 0.0,
    "climb": 0.0,
}

position_history = deque(maxlen=HISTORY_SIZE)


def update_telemetry():
    while True:
        msg = master.recv_match(blocking=False)

        if msg is None:
            break

        msg_type = msg.get_type()

        if msg_type == "GLOBAL_POSITION_INT":
            latest["lat"] = msg.lat / 1e7
            latest["lon"] = msg.lon / 1e7
            latest["alt"] = msg.relative_alt / 1000.0
            latest["heading"] = msg.hdg / 100.0

        elif msg_type == "VFR_HUD":
            latest["speed"] = msg.groundspeed
            latest["climb"] = msg.climb


def geographic_to_radar(lat, lon):
    earth_radius = 6371000.0

    lat1 = math.radians(HOME_LAT)
    lat2 = math.radians(lat)

    delta_lat = math.radians(lat - HOME_LAT)
    delta_lon = math.radians(lon - HOME_LON)

    north = earth_radius * delta_lat
    east = (
        earth_radius
        * math.cos((lat1 + lat2) / 2)
        * delta_lon
    )

    distance = math.sqrt(north ** 2 + east ** 2)
    bearing = math.degrees(math.atan2(east, north)) % 360

    return distance, bearing


plt.style.use("dark_background")

fig = plt.figure(figsize=(12, 9))
ax = fig.add_subplot(111, projection="polar")

ax.set_theta_zero_location("N")
ax.set_theta_direction(-1)
ax.set_ylim(0, RADAR_RANGE_M)

ax.set_title(
    "PX4 SITL | SYNTHETIC SURVEILLANCE RADAR",
    color="lime",
    pad=25,
    fontsize=14
)

ax.set_facecolor("#020b08")
fig.patch.set_facecolor("#020b08")

ax.set_rgrids(
    [200, 400, 600, 800, 1000],
    labels=["200m", "400m", "600m", "800m", "1000m"],
    color="lime",
    alpha=0.5
)

ax.set_thetagrids(
    range(0, 360, 30),
    color="lime",
    alpha=0.6
)

sweep_line, = ax.plot(
    [0, 0],
    [0, RADAR_RANGE_M],
    color="lime",
    linewidth=1.5,
    alpha=0.9
)

target_dot, = ax.plot(
    [],
    [],
    "o",
    color="red",
    markersize=10,
    label="PX4 SITL"
)

trail_line, = ax.plot(
    [],
    [],
    color="red",
    linewidth=1.2,
    alpha=0.6
)

target_label = ax.text(0, 0, "", color="white", fontsize=9)

synthetic_artists = []

for target in targets:
    dot, = ax.plot(
        [],
        [],
        marker="o",
        linestyle="None",
        markersize=8,
        color="orange"
    )

    label = ax.text(
        0, 0, target.name,
        color="orange",
        fontsize=8
    )

    synthetic_artists.append((target, dot, label))

info = fig.text(
    0.02, 0.02, "",
    color="lime",
    fontsize=10,
    family="monospace"
)

ax.legend(
    loc="upper right",
    facecolor="#102018",
    labelcolor="white"
)

start_time = time.time()


def animate(frame):
    update_telemetry()

    elapsed = time.time() - start_time

    sweep_angle = math.radians(
        (elapsed * SWEEP_SPEED) % 360
    )

    sweep_line.set_data(
        [sweep_angle, sweep_angle],
        [0, RADAR_RANGE_M]
    )

    distance, bearing = geographic_to_radar(
        latest["lat"],
        latest["lon"]
    )

    if distance <= RADAR_RANGE_M:
        angle = math.radians(bearing)

        target_dot.set_data([angle], [distance])
        target_label.set_position((angle, distance))
        target_label.set_text("PX4 SITL")

        position_history.append((angle, distance))

        if position_history:
            trail_line.set_data(
                [p[0] for p in position_history],
                [p[1] for p in position_history]
            )
    else:
        target_dot.set_data([], [])
        target_label.set_text("")
        trail_line.set_data([], [])

    for target, dot, label in synthetic_artists:
        data = target.update()

        angle = math.radians(data["bearing"])
        target_range = data["range"]

        dot.set_data([angle], [target_range])
        label.set_position((angle, target_range))
        label.set_text(target.name)

    info.set_text(
        f"PX4 SITL TELEMETRY\n"
        f"Latitude : {latest['lat']:.7f}\n"
        f"Longitude: {latest['lon']:.7f}\n"
        f"Altitude : {latest['alt']:.2f} m\n"
        f"Heading  : {latest['heading']:.1f} deg\n"
        f"Speed    : {latest['speed']:.2f} m/s\n"
        f"Climb    : {latest['climb']:.2f} m/s\n"
        f"Mode     : SYNTHETIC POSITION PLOT\n"
        f"Targets  : {len(targets)} synthetic"
    )

    return (
        sweep_line,
        target_dot,
        trail_line,
        target_label,
        info,
        *[
            artist
            for pair in synthetic_artists
            for artist in pair[1:]
        ]
    )


ani = FuncAnimation(
    fig,
    animate,
    interval=UPDATE_MS,
    blit=False,
    cache_frame_data=False
)

try:
    plt.show()
finally:
    master.close()
    print("Radar display stopped.")
