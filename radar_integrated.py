import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from matplotlib.widgets import Button, RadioButtons
import csv
import json
import math
import os
import time
from collections import deque
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("QtAgg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from pymavlink import mavutil

from radar_engine import SyntheticRadar
from target_tracker import targets
from target_tracker_engine import MultiTargetTracker
from iff.identification import SyntheticIFF
from interception_simulator import InterceptionSimulator


# =========================================
# CONFIGURATION
# =========================================

MAVLINK_PORT = "udpin:0.0.0.0:14601"
RADAR_RANGE = 1000.0
SWEEP_SPEED = 30.0
UPDATE_MS = 1000

HOME_LAT = 47.3979712
HOME_LON = 8.5461638

LOG_DIRECTORY = "logs"
EVENT_FILE = os.path.join(LOG_DIRECTORY, "radar_events.csv")
SECURITY_STATUS_FILE = os.path.join(
    LOG_DIRECTORY, "security_status.json"
)

IFF_COLORS = {
    "FRIEND": "lime",
    "UNKNOWN": "yellow",
    "UNTRUSTED": "red"
}

os.makedirs(LOG_DIRECTORY, exist_ok=True)


# =========================================
# INITIALIZE SYSTEMS
# =========================================

print("Initializing integrated C-UAS dashboard...")

radar = SyntheticRadar()

tracker = MultiTargetTracker(
    association_gate=100.0,
    alpha=0.65,
    beta=0.15,
    confirmation_hits=2,
    max_misses=5
)

iff = SyntheticIFF()
interception = InterceptionSimulator()

previous_tracks = {}
event_history = deque(maxlen=12)
assessment_cache = {}


# =========================================
# EVENT LOGGING
# =========================================

def log_event(event_type, track_id, details):

    timestamp = datetime.now().astimezone().isoformat(
        timespec="seconds"
    )

    event = {
        "timestamp": timestamp,
        "event": event_type,
        "track_id": track_id,
        "details": details
    }

    event_history.appendleft(event)

    file_exists = os.path.exists(EVENT_FILE)

    with open(EVENT_FILE, "a", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "timestamp", "event", "track_id", "details"
            ]
        )

        if not file_exists or os.path.getsize(EVENT_FILE) == 0:
            writer.writeheader()

        writer.writerow(event)


# =========================================
# PX4 CONNECTION
# =========================================

print("Connecting to PX4 SITL...")

master = mavutil.mavlink_connection(
    MAVLINK_PORT,
    source_system=255
)

if master.wait_heartbeat(timeout=30) is None:
    raise SystemExit("PX4 heartbeat not received.")

print("PX4 HEARTBEAT RECEIVED")


EXPECTED_PX4_SYSTEM_ID = 1

latest = {
    "lat": HOME_LAT,
    "lon": HOME_LON,
    "alt": 0.0,
    "heading": 0.0,
    "speed": 0.0,
    "last_message_time": None,
    "unexpected_source_count": 0,
    "last_unexpected_source": None
}

def update_px4():

    while True:
        msg = master.recv_match(blocking=False)

        if msg is None:
            break

        message_type = msg.get_type()

        if message_type not in (
            "GLOBAL_POSITION_INT",
            "VFR_HUD"
        ):
            continue

        source_id = msg.get_srcSystem()

        if source_id != EXPECTED_PX4_SYSTEM_ID:
            latest["unexpected_source_count"] += 1
            latest["last_unexpected_source"] = source_id
            log_event(
                "UNEXPECTED_MAVLINK_SOURCE",
                "PX4",
                f"Unexpected telemetry system ID: {source_id}"
            )
            continue

        if message_type == "GLOBAL_POSITION_INT":
            latest["lat"] = msg.lat / 1e7
            latest["lon"] = msg.lon / 1e7
            latest["alt"] = msg.relative_alt / 1000.0
            latest["heading"] = msg.hdg / 100.0
            latest["last_message_time"] = time.monotonic()

        elif msg.get_type() == "VFR_HUD":
            latest["speed"] = msg.groundspeed
            latest["last_message_time"] = time.monotonic()
def get_px4_telemetry_status():

    last_message = latest["last_message_time"]

    if last_message is None:
        return "NO DATA"

    age = time.monotonic() - last_message

    if age <= 3.0:
        return "LIVE"

    return "STALE"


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

    distance = math.hypot(north, east)

    bearing = (
        math.degrees(math.atan2(east, north)) % 360
    )

    return distance, bearing


# =========================================
# SYNTHETIC TARGET GENERATION
# =========================================

def get_target_states():

    states = []

    for target in targets:

        position = target.update()

        states.append({
            "name": position["name"],
            "range": position["range"],
            "bearing": position["bearing"],
            "radial_velocity": (
                target.speed * target.direction
            )
        })

    return states


# =========================================
# RADAR DETECTION ASSOCIATION
# =========================================

def perform_radar_scan():

    target_states = get_target_states()
    results = radar.process_scan(target_states)

    associated = []
    used_targets = set()

    for detection in results["detections"]:

        best_target = None
        best_error = float("inf")

        for index, target in enumerate(target_states):

            if index in used_targets:
                continue

            error = abs(
                detection["range_m"] - target["range"]
            )

            if error < best_error:
                best_error = error
                best_target = (index, target)

        if best_target is None or best_error > 40:
            continue

        index, target = best_target
        used_targets.add(index)

        associated.append({
            "name": target["name"],
            "range": detection["range_m"],
            "bearing": target["bearing"],
            "velocity": detection["radial_velocity_mps"]
        })

    return associated


# =========================================
# TRACKING AND IFF
# =========================================

def update_tracks_and_events(detections):

    global previous_tracks

    tracked = tracker.update(
        detections,
        timestamp=time.monotonic()
    )

    identified = iff.identify_tracks(tracked)

    current_tracks = {
        track["track_id"]: track
        for track in identified
    }

    for track_id, track in current_tracks.items():

        old = previous_tracks.get(track_id)

        if old is None:

            log_event(
                "NEW TRACK",
                track_id,
                f'Range {track["range"]:.1f} m'
            )

            log_event(
                "IFF ASSIGNED",
                track_id,
                track["iff"]
            )

        if (
            track["status"] == "CONFIRMED"
            and old is not None
            and old["status"] == "TENTATIVE"
        ):

            log_event(
                "TRACK CONFIRMED",
                track_id,
                f'Range {track["range"]:.1f} m'
            )

        if (
            old is not None
            and old["status"] != "COASTING"
            and track["status"] == "COASTING"
        ):

            log_event(
                "TRACK COASTING",
                track_id,
                "Detection temporarily missing"
            )

    for track_id in previous_tracks:

        if track_id not in current_tracks:
            log_event(
                "TRACK LOST",
                track_id,
                "Track removed after missed scans"
            )

    previous_tracks = current_tracks.copy()

    return identified


# =========================================
# INTERCEPTION ELIGIBILITY ASSESSMENT
# =========================================

def assess_interception_tracks(tracks):

    results = {}

    for track in tracks:

        track_id = track["track_id"]

        assessment_input = {
            "track_id": track_id,
            "range": track["range"],
            "bearing": track["bearing"],
            "status": track["status"],
            "hits": track["hits"]
        }

        # Only write a new assessment when eligibility changes.
        state = (
            track["status"],
            track["confirmed"]
        )

        if assessment_cache.get(track_id) != state:

            result = interception.assess_track(
                assessment_input
            )

            assessment_cache[track_id] = state

            log_event(
                "INTERCEPTION ASSESSMENT",
                track_id,
                result["assessment"]
            )

        if track["status"] == "CONFIRMED":
            results[track_id] = "READY"
        else:
            results[track_id] = "NOT ELIGIBLE"

    return results


# =========================================
# READ SAVED INTERCEPTION HISTORY
# =========================================

def read_interception_history():

    path = interception.log_file

    if not path.exists():
        return []

    try:
        with path.open("r", newline="") as file:
            rows = list(csv.DictReader(file))

        outcomes = [
            row for row in rows
            if row.get("event") == "SCENARIO OUTCOME"
        ]

        return outcomes[-5:][::-1]

    except (OSError, csv.Error):
        return []


# =========================================
# SECURITY STATUS
# =========================================

def read_security_status():

    try:

        with open(SECURITY_STATUS_FILE, "r") as file:
            data = json.load(file)

        age = (
            time.time()
            - Path(SECURITY_STATUS_FILE).stat().st_mtime
        )

        data["receiver_online"] = (
            data.get("receiver_running", False)
            and age < 5
        )

        return data

    except (OSError, ValueError):
        return {"receiver_online": False}


# =========================================
# DASHBOARD LAYOUT
# =========================================

plt.style.use("dark_background")

fig = plt.figure(figsize=(17, 11))
fig.patch.set_facecolor("#020b08")

fig.suptitle(
    "PX4 SITL | SYNTHETIC C-UAS SURVEILLANCE DASHBOARD",
    color="lime",
    fontsize=15,
    y=0.98
)

layout = fig.add_gridspec(
    1,
    2,
    width_ratios=[1.55, 1],
    wspace=0.12
)

ax = fig.add_subplot(
    layout[0, 0],
    projection="polar"
)

right = layout[0, 1].subgridspec(
    4,
    1,
    height_ratios=[1.45, 0.70, 1.15, 0.75],
    hspace=0.22
)

ax_table = fig.add_subplot(right[0, 0])
ax_interception = fig.add_subplot(right[1, 0])
ax_security = fig.add_subplot(right[2, 0])
ax_log = fig.add_subplot(right[3, 0])

ax.set_theta_zero_location("N")
ax.set_theta_direction(-1)
ax.set_ylim(0, RADAR_RANGE)

ax.set_title(
    "PPI RADAR DISPLAY",
    color="lime",
    fontsize=12,
    pad=20
)

ax.set_facecolor("#020b08")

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

for panel in (
    ax_table,
    ax_interception,
    ax_security,
    ax_log
):

    panel.set_facecolor("#06130d")
    panel.set_xticks([])
    panel.set_yticks([])

    for spine in panel.spines.values():
        spine.set_color("#356b43")


# =========================================
# PANEL TEXT
# =========================================

table_text = ax_table.text(
    0.03, 0.95, "",
    transform=ax_table.transAxes,
    va="top",
    ha="left",
    fontsize=8,
    family="monospace",
    color="white"
)

interception_text = ax_interception.text(
    0.03, 0.95, "",
    transform=ax_interception.transAxes,
    va="top",
    ha="left",
    fontsize=8,
    family="monospace",
    color="cyan"
)

security_text = ax_security.text(
    0.03, 0.95, "",
    transform=ax_security.transAxes,
    va="top",
    ha="left",
    fontsize=8,
    family="monospace",
    color="lime"
)

log_text = ax_log.text(
    0.03, 0.95, "",
    transform=ax_log.transAxes,
    va="top",
    ha="left",
    fontsize=8,
    family="monospace",
    color="lime"
)

telemetry_text = fig.text(
    0.025, 0.015, "",
    color="lime",
    fontsize=9,
    family="monospace"
)


# =========================================
# RADAR SWEEP AND PX4 MARKER
# =========================================

sweep_line, = ax.plot(
    [0, 0],
    [0, RADAR_RANGE],
    color="lime",
    linewidth=1.5
)

px4_dot, = ax.plot(
    [], [],
    "o",
    color="cyan",
    markersize=10,
    label="PX4 SITL"
)

px4_label = ax.text(
    0, 0, "",
    color="white",
    fontsize=8
)

ax.legend(
    loc="upper right",
    facecolor="#102018",
    labelcolor="white"
)


# =========================================
# TRACK GRAPHICS
# =========================================

track_artists = {}


def get_track_artists(track_id):

    if track_id not in track_artists:

        dot, = ax.plot(
            [], [],
            marker="o",
            linestyle="None",
            markersize=9
        )

        trail, = ax.plot(
            [], [],
            linewidth=1.2,
            alpha=0.5
        )

        label = ax.text(
            0, 0, "",
            fontsize=8
        )

        track_artists[track_id] = {
            "dot": dot,
            "trail": trail,
            "label": label
        }

    return track_artists[track_id]


# =========================================
# MANUAL SCENARIO CONTROL PANEL
# =========================================


selected_track_id = None
available_track_ids = []
selected_assessment = None
control_status = "Select a track and assess it."


# Bottom control area
ax_controls = fig.add_axes([0.05, 0.035, 0.90, 0.09])
ax_controls.set_facecolor("#06130d")
ax_controls.set_xticks([])
ax_controls.set_yticks([])

ax_controls.set_title(
    "MANUAL OFFLINE SCENARIO CONTROLS",
    color="cyan",
    fontsize=10
)

# Track selector
ax_track = fig.add_axes([0.07, 0.045, 0.15, 0.045])
track_selector = RadioButtons(
    ax_track,
    ["No tracks"],
    active=0
)

# Assessment button
ax_assess = fig.add_axes([0.25, 0.045, 0.13, 0.045])
assess_button = Button(
    ax_assess,
    "ASSESS"
)

# Outcome buttons
ax_success = fig.add_axes([0.42, 0.045, 0.14, 0.045])
success_button = Button(
    ax_success,
    "SIMULATED SUCCESS"
)

ax_failure = fig.add_axes([0.59, 0.045, 0.14, 0.045])
failure_button = Button(
    ax_failure,
    "SIMULATED FAILURE"
)

ax_indeterminate = fig.add_axes([0.76, 0.045, 0.14, 0.045])
indeterminate_button = Button(
    ax_indeterminate,
    "INDETERMINATE"
)

control_status_text = fig.text(
    0.05,
    0.015,
    "Status: Select a track and assess it.",
    color="cyan",
    fontsize=9
)

# Outcome controls start disabled
success_button.active = False
failure_button.active = False
indeterminate_button.active = False


def selected_track():

    for track in latest_tracks:

        if track["track_id"] == selected_track_id:
            return track

    return None



def refresh_track_selector():

    global selected_track_id
    global selected_assessment
    global track_selector
    global available_track_ids

    current_ids = [
        track["track_id"]
        for track in latest_tracks
    ]

    # Do nothing if the available track list has not changed.
    if current_ids == available_track_ids:
        return

    available_track_ids = current_ids

    if not current_ids:

        selected_track_id = None
        selected_assessment = None

        success_button.active = False
        failure_button.active = False
        indeterminate_button.active = False

        control_status_text.set_text(
            "No active tracks available."
        )

    else:

        if selected_track_id not in current_ids:
            selected_track_id = current_ids[0]

        selected_assessment = None

        success_button.active = False
        failure_button.active = False
        indeterminate_button.active = False

    # Rebuild only when the track list changes.
    old_ax = track_selector.ax
    old_ax.clear()

    if current_ids:

        track_selector = RadioButtons(
            old_ax,
            current_ids,
            active=current_ids.index(selected_track_id)
        )

        track_selector.on_clicked(
            on_track_selected
        )

    else:

        track_selector = RadioButtons(
            old_ax,
            ["No tracks"],
            active=0
        )

    fig.canvas.draw_idle()


def on_track_selected(label):

    global selected_track_id
    global selected_assessment

    selected_track_id = label
    selected_assessment = None

    success_button.active = False
    failure_button.active = False
    indeterminate_button.active = False

    control_status_text.set_text(
        f"Selected {label}. Click ASSESS."
    )

    fig.canvas.draw_idle()


def on_assess_clicked(event):

    global selected_assessment

    track = selected_track()

    if track is None:
        control_status_text.set_text(
            "Selected track is not currently available."
        )
        fig.canvas.draw_idle()
        return

    assessment_input = {
        "track_id": track["track_id"],
        "range": track["range"],
        "bearing": track["bearing"],
        "status": track["status"],
        "hits": track["hits"]
    }

    selected_assessment = interception.assess_track(
        assessment_input
    )

    ready = (
        selected_assessment["assessment"] == "READY"
    )

    success_button.active = ready
    failure_button.active = ready
    indeterminate_button.active = ready

    control_status_text.set_text(
        f'{track["track_id"]}: '
        f'{selected_assessment["assessment"]} - '
        f'{selected_assessment["reason"]}'
    )

    fig.canvas.draw_idle()


def record_manual_outcome(outcome):

    global selected_assessment

    track = selected_track()

    if track is None or selected_assessment is None:
        control_status_text.set_text(
            "Assess a currently available track first."
        )
        fig.canvas.draw_idle()
        return

    assessment_input = {
        "track_id": track["track_id"],
        "range": track["range"],
        "bearing": track["bearing"],
        "status": track["status"],
        "hits": track["hits"]
    }

    # Recheck eligibility immediately before recording.
    current = interception.assess_track(
        assessment_input
    )

    if current["assessment"] != "READY":
        success_button.active = False
        failure_button.active = False
        indeterminate_button.active = False

        control_status_text.set_text(
            "Outcome rejected: track is no longer confirmed."
        )
        fig.canvas.draw_idle()
        return

    try:

        scenario = interception.record_scenario(
            assessment_input,
            outcome
        )

        control_status_text.set_text(
            f'Saved {scenario["track_id"]}: '
            f'{scenario["outcome"]}'
        )

        log_event(
            "SCENARIO OUTCOME",
            scenario["track_id"],
            scenario["outcome"]
        )

        selected_assessment = None

        success_button.active = False
        failure_button.active = False
        indeterminate_button.active = False

    except ValueError as error:

        control_status_text.set_text(str(error))

    fig.canvas.draw_idle()


# Connect controls
track_selector.on_clicked(on_track_selected)
assess_button.on_clicked(on_assess_clicked)

success_button.on_clicked(
    lambda event: record_manual_outcome(
        "SIMULATED SUCCESS"
    )
)

failure_button.on_clicked(
    lambda event: record_manual_outcome(
        "SIMULATED FAILURE"
    )
)

indeterminate_button.on_clicked(
    lambda event: record_manual_outcome(
        "INDETERMINATE"
    )
)

# =========================================
# ANIMATION
# =========================================

scan_duration = 0.0
latest_tracks = []
start_time = time.monotonic()


def animate(frame):

    global scan_duration
    global latest_tracks

    update_px4()

    elapsed = time.monotonic() - start_time

    sweep_angle = math.radians(
        (elapsed * SWEEP_SPEED) % 360
    )

    sweep_line.set_data(
        [sweep_angle, sweep_angle],
        [0, RADAR_RANGE]
    )

    distance, bearing = geographic_to_radar(
        latest["lat"],
        latest["lon"]
    )

    if distance <= RADAR_RANGE:

        angle = math.radians(bearing)

        px4_dot.set_data([angle], [distance])
        px4_label.set_position((angle, distance))
        px4_label.set_text("PX4 SITL")

    else:

        px4_dot.set_data([], [])
        px4_label.set_text("")

    scan_start = time.monotonic()

    try:

        detections = perform_radar_scan()

        latest_tracks = update_tracks_and_events(
            detections
        )

        scan_duration = time.monotonic() - scan_start

    except Exception as error:

        print("Dashboard processing error:", error)

    eligibility = assess_interception_tracks(
        latest_tracks
    )
    refresh_track_selector()
    # -------------------------------------
    # DRAW RADAR TRACKS
    # -------------------------------------

    active_ids = set()

    for track in latest_tracks:

        track_id = track["track_id"]
        active_ids.add(track_id)

        artists = get_track_artists(track_id)

        distance = track["range"]
        bearing = track["bearing"]

        category = track["iff"]
        color = IFF_COLORS.get(category, "white")

        artists["dot"].set_color(color)
        artists["trail"].set_color(color)
        artists["label"].set_color(color)

        if distance <= RADAR_RANGE:

            angle = math.radians(bearing)

            artists["dot"].set_data([angle], [distance])
            artists["label"].set_position((angle, distance))

            artists["label"].set_text(
                f'{track_id} | {category}'
            )

            history = track["history"]

            trail_angles = [
                math.atan2(x, y) % (2 * math.pi)
                for x, y in history
            ]

            trail_ranges = [
                math.hypot(x, y)
                for x, y in history
            ]

            artists["trail"].set_data(
                trail_angles,
                trail_ranges
            )

        else:

            artists["dot"].set_data([], [])
            artists["label"].set_text("")
            artists["trail"].set_data([], [])

    for track_id, artists in track_artists.items():

        if track_id not in active_ids:

            artists["dot"].set_data([], [])
            artists["label"].set_text("")
            artists["trail"].set_data([], [])

    # -------------------------------------
    # TARGET INFORMATION
    # -------------------------------------

    table_lines = [
        "TARGET INFORMATION",
        "=" * 58,
        "ID       RANGE  BEARING  STATUS       IFF",
        "-" * 58
    ]

    for track in latest_tracks:

        table_lines.append(
            f'{track["track_id"]:<8} '
            f'{track["range"]:>6.1f} '
            f'{track["bearing"]:>7.1f} '
            f'{track["status"]:<12} '
            f'{track["iff"]}'
        )

    if not latest_tracks:
        table_lines.append("No active tracks")

    last_message = latest["last_message_time"]

    if last_message is None:
        telemetry_age = "N/A"
    else:
        telemetry_age = (
            f"{time.monotonic() - last_message:.1f} s"
        )

    table_lines.extend([
        "",
        "PX4 SITL TELEMETRY",
        f'Link status: {get_px4_telemetry_status()}',
        f'Last update: {telemetry_age}',
        f'Latitude : {latest["lat"]:.7f}',
        f'Longitude: {latest["lon"]:.7f}',
        f'Altitude : {latest["alt"]:.2f} m',
        f'Heading  : {latest["heading"]:.1f} deg',
        f'Speed    : {latest["speed"]:.2f} m/s'
    ])

    table_text.set_text("\n".join(table_lines))

    # -------------------------------------
    # INTERCEPTION ASSESSMENT PANEL
    # -------------------------------------

    interception_lines = [
        "OFFLINE SCENARIO ASSESSMENT",
        "=" * 43,
        "TRACK       ELIGIBILITY",
        "-" * 43
    ]

    for track in latest_tracks:

        track_id = track["track_id"]
        status = eligibility.get(
            track_id, "INSUFFICIENT DATA"
        )

        interception_lines.append(
            f"{track_id:<12} {status}"
        )

    if not latest_tracks:
        interception_lines.append("No tracks to assess")

    interception_lines.extend([
        "",
        "RECENT FICTIONAL OUTCOMES",
        "-" * 43
    ])

    outcomes = read_interception_history()

    if outcomes:

        for row in outcomes:

            interception_lines.append(
                f'{row.get("track_id", "?")}: '
                f'{row.get("outcome", "?")}'
            )

    else:
        interception_lines.append("No outcomes recorded")

    interception_lines.extend([
        "",
        "Assessment only - no aircraft control."
    ])

    interception_text.set_text(
        "\n".join(interception_lines)
    )

    # -------------------------------------
    # SECURITY PANEL
    # -------------------------------------

    security = read_security_status()

    if security.get("receiver_online", False):
        receiver_state = "ONLINE"
        receiver_color = "lime"
    else:
        receiver_state = "OFFLINE / STALE"
        receiver_color = "red"

    security_lines = [
        "SECURITY MONITOR",
        "=" * 40,
        f"Receiver        : {receiver_state}",
        f"Authenticated   : {security.get('authenticated', 0)}",
        f"HMAC failures   : {security.get('hmac_failures', 0)}",
        f"Replay rejected : {security.get('replay_rejected', 0)}",
        f"CAT048 decoded  : {security.get('cat048_decoded', 0)}",
        f"CAT062 decoded  : {security.get('cat062_decoded', 0)}",
        f"Invalid ASTERIX : {security.get('invalid_asterix', 0)}",
        "",
        "MAVLINK SOURCE MONITOR",
        f"Expected PX4 ID : {EXPECTED_PX4_SYSTEM_ID}",
        "Monitor status  : ACTIVE",
        f"Unexpected IDs  : {latest['unexpected_source_count']}",
        f"Last source ID  : {latest['last_unexpected_source']}"
    ]

    security_text.set_text("\n".join(security_lines))
    security_text.set_color(receiver_color)

    # -------------------------------------
    # EVENT LOG
    # -------------------------------------

    log_lines = [
        "SYSTEM EVENT LOG",
        "=" * 43
    ]

    for event in event_history:

        log_lines.append(
            f'{event["timestamp"][-8:]} '
            f'{event["event"][:17]:<17} '
            f'{event["track_id"]}'
        )

        log_lines.append(
            f'  {event["details"]}'
        )

    if not event_history:
        log_lines.append("Waiting for events...")

    log_text.set_text("\n".join(log_lines))

    # -------------------------------------
    # STATUS FOOTER
    # -------------------------------------

    counts = {
        "FRIEND": 0,
        "UNKNOWN": 0,
        "UNTRUSTED": 0
    }

    for track in latest_tracks:
        category = track["iff"]

        if category in counts:
            counts[category] += 1

    confirmed = sum(
        1 for track in latest_tracks
        if track["confirmed"]
    )

    ready = sum(
        1 for value in eligibility.values()
        if value == "READY"
    )

    telemetry_text.set_text(
        f"RADAR ACTIVE | "
        f"TRACKS: {len(latest_tracks)} | "
        f"CONFIRMED: {confirmed} | "
        f"ELIGIBLE: {ready} | "
        f"FRIEND: {counts['FRIEND']} | "
        f"UNKNOWN: {counts['UNKNOWN']} | "
        f"UNTRUSTED: {counts['UNTRUSTED']} | "
        f"SCAN: {scan_duration:.2f}s"
    )

    return (
        sweep_line,
        px4_dot,
        px4_label,
        table_text,
        interception_text,
        security_text,
        log_text,
        telemetry_text,
        *[
            artist
            for artists in track_artists.values()
            for artist in artists.values()
        ]
    )


# =========================================
# START DASHBOARD
# =========================================

ani = FuncAnimation(
    fig,
    animate,
    interval=UPDATE_MS,
    blit=False,
    cache_frame_data=False
)

print("Starting integrated radar dashboard...")
print("Radar event log:", EVENT_FILE)
print("Interception log:", interception.log_file)

try:
    plt.show()

finally:
    master.close()
    print("Integrated dashboard stopped.")
