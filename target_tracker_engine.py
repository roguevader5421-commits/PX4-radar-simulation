
import math
import time
from collections import deque


class Track:
    def __init__(self, track_id, detection, timestamp):
        self.track_id = track_id

        self.x, self.y = self.polar_to_xy(
            detection["range"],
            detection["bearing"]
        )

        angle = math.radians(detection["bearing"])
        radial_velocity = detection["velocity"]

        self.vx = radial_velocity * math.sin(angle)
        self.vy = radial_velocity * math.cos(angle)

        self.range = detection["range"]
        self.bearing = detection["bearing"]
        self.radial_velocity = radial_velocity

        self.hits = 1
        self.misses = 0
        self.confirmed = False
        self.status = "TENTATIVE"

        self.last_update = timestamp
        self.history = deque(maxlen=100)

        self.history.append((self.x, self.y))

    @staticmethod
    def polar_to_xy(distance, bearing):
        angle = math.radians(bearing)

        x = distance * math.sin(angle)
        y = distance * math.cos(angle)

        return x, y

    @staticmethod
    def xy_to_polar(x, y):
        distance = math.hypot(x, y)

        bearing = (
            math.degrees(math.atan2(x, y)) % 360
        )

        return distance, bearing

    def predict(self, timestamp):
        dt = max(0.0, timestamp - self.last_update)

        self.x += self.vx * dt
        self.y += self.vy * dt

        return self.x, self.y

    def update(self, detection, timestamp, alpha, beta):
        dt = max(0.001, timestamp - self.last_update)

        measured_x, measured_y = self.polar_to_xy(
            detection["range"],
            detection["bearing"]
        )

        predicted_x, predicted_y = self.x, self.y

        residual_x = measured_x - predicted_x
        residual_y = measured_y - predicted_y

        # Alpha-beta position correction
        self.x = predicted_x + alpha * residual_x
        self.y = predicted_y + alpha * residual_y

        # Alpha-beta velocity correction
        self.vx += beta * residual_x / dt
        self.vy += beta * residual_y / dt

        self.range, self.bearing = self.xy_to_polar(
            self.x,
            self.y
        )

        angle = math.radians(self.bearing)

        self.radial_velocity = (
            self.vx * math.sin(angle)
            + self.vy * math.cos(angle)
        )

        self.hits += 1
        self.misses = 0
        self.last_update = timestamp

        self.history.append((self.x, self.y))

        if self.hits >= 2:
            self.confirmed = True
            self.status = "CONFIRMED"

    def mark_missed(self):
        self.misses += 1

        if self.confirmed:
            self.status = "COASTING"
        else:
            self.status = "TENTATIVE"


class MultiTargetTracker:
    def __init__(
        self,
        association_gate=100.0,
        alpha=0.65,
        beta=0.15,
        confirmation_hits=2,
        max_misses=5
    ):
        self.tracks = {}

        self.next_id = 1

        self.association_gate = association_gate
        self.alpha = alpha
        self.beta = beta

        self.confirmation_hits = confirmation_hits
        self.max_misses = max_misses

        self.last_scan_time = None

    def create_track(self, detection, timestamp):
        track_id = f"TRK-{self.next_id:03d}"
        self.next_id += 1

        track = Track(
            track_id,
            detection,
            timestamp
        )

        self.tracks[track_id] = track

    def update(self, detections, timestamp=None):
        if timestamp is None:
            timestamp = time.monotonic()

        # Predict existing track positions
        predictions = {}

        for track_id, track in self.tracks.items():
            predictions[track_id] = track.predict(timestamp)

        # Calculate detection-to-track distances
        possible_matches = []

        for track_id, predicted in predictions.items():
            for detection_index, detection in enumerate(detections):

                measured = Track.polar_to_xy(
                    detection["range"],
                    detection["bearing"]
                )

                distance = math.hypot(
                    predicted[0] - measured[0],
                    predicted[1] - measured[1]
                )

                if distance <= self.association_gate:
                    possible_matches.append(
                        (distance, track_id, detection_index)
                    )

        # Greedy nearest-neighbour association
        possible_matches.sort(key=lambda item: item[0])

        matched_tracks = set()
        matched_detections = set()

        for distance, track_id, detection_index in possible_matches:

            if track_id in matched_tracks:
                continue

            if detection_index in matched_detections:
                continue

            self.tracks[track_id].update(
                detections[detection_index],
                timestamp,
                self.alpha,
                self.beta
            )

            matched_tracks.add(track_id)
            matched_detections.add(detection_index)

        # Mark tracks without a detection
        for track_id, track in list(self.tracks.items()):

            if track_id not in matched_tracks:
                track.mark_missed()

        # Create tracks for unmatched detections
        for index, detection in enumerate(detections):

            if index not in matched_detections:
                self.create_track(detection, timestamp)

        # Remove stale tracks
        expired = [
            track_id
            for track_id, track in self.tracks.items()
            if track.misses >= self.max_misses
        ]

        for track_id in expired:
            del self.tracks[track_id]

        self.last_scan_time = timestamp

        return self.get_tracks()

    def get_tracks(self, confirmed_only=False):
        output = []

        for track in self.tracks.values():

            if confirmed_only and not track.confirmed:
                continue

            output.append({
                "track_id": track.track_id,
                "range": track.range,
                "bearing": track.bearing,
                "radial_velocity": track.radial_velocity,
                "hits": track.hits,
                "misses": track.misses,
                "status": track.status,
                "confirmed": track.confirmed,
                "history": list(track.history)
            })

        return output


# -----------------------------------------
# STANDALONE TRACKER TEST
# -----------------------------------------

if __name__ == "__main__":

    tracker = MultiTargetTracker()

    test_scans = [
        [
            {
                "name": "TARGET-01",
                "range": 250.0,
                "bearing": 45.0,
                "velocity": -2.0
            },
            {
                "name": "TARGET-02",
                "range": 500.0,
                "bearing": 180.0,
                "velocity": 1.0
            },
            {
                "name": "TARGET-03",
                "range": 750.0,
                "bearing": 270.0,
                "velocity": -0.5
            }
        ],
        [
            {
                "name": "TARGET-01",
                "range": 248.0,
                "bearing": 48.0,
                "velocity": -2.0
            },
            {
                "name": "TARGET-02",
                "range": 501.0,
                "bearing": 183.0,
                "velocity": 1.0
            },
            {
                "name": "TARGET-03",
                "range": 749.5,
                "bearing": 273.0,
                "velocity": -0.5
            }
        ],
        [
            {
                "name": "TARGET-01",
                "range": 246.0,
                "bearing": 51.0,
                "velocity": -2.0
            },
            {
                "name": "TARGET-02",
                "range": 502.0,
                "bearing": 186.0,
                "velocity": 1.0
            },
            {
                "name": "TARGET-03",
                "range": 749.0,
                "bearing": 276.0,
                "velocity": -0.5
            }
        ]
    ]

    print("\nMULTI-TARGET TRACKING TEST")
    print("=" * 65)

    start = time.monotonic()

    for scan_number, detections in enumerate(test_scans):

        timestamp = start + scan_number

        tracks = tracker.update(
            detections,
            timestamp
        )

        print(f"\nSCAN {scan_number + 1}")
        print("-" * 65)

        for track in tracks:

            print(
                f'{track["track_id"]} | '
                f'Range: {track["range"]:.1f} m | '
                f'Bearing: {track["bearing"]:.1f} deg | '
                f'Velocity: {track["radial_velocity"]:.2f} m/s | '
                f'Status: {track["status"]} | '
                f'Hits: {track["hits"]}'
            )

    print("\nTRACKING TEST COMPLETE")
