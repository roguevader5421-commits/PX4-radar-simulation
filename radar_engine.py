
import math
from dataclasses import dataclass

import numpy as np


# -----------------------------------------
# RADAR CONFIGURATION
# -----------------------------------------

@dataclass
class RadarConfig:
    sample_rate: float = 20e6
    carrier_frequency: float = 10e9
    bandwidth: float = 5e6
    pulse_width: float = 2e-6

    pulse_count: int = 2048
    pri: float = 20e-6

    noise_level: float = 0.03
    clutter_level: float = 0.015

    detection_threshold_factor: float = 8.0

    speed_of_light: float = 299792458.0


class SyntheticRadar:
    def __init__(self, config=None):
        self.config = config or RadarConfig()

        self.sample_count = int(
            self.config.sample_rate * self.config.pri
        )

        self.pulse_samples = max(
            2,
            int(
                self.config.sample_rate
                * self.config.pulse_width
            )
        )

        self.pulse = self.generate_pulse()

    # -------------------------------------
    # TRANSMITTED LFM PULSE
    # -------------------------------------

    def generate_pulse(self):
        cfg = self.config

        t = (
            np.arange(self.pulse_samples)
            / cfg.sample_rate
        )

        chirp_rate = cfg.bandwidth / cfg.pulse_width

        phase = (
            np.pi * chirp_rate * t**2
            - np.pi * cfg.bandwidth * t
        )

        pulse = np.exp(1j * phase)

        # Normalize transmitted pulse energy
        pulse /= np.sqrt(np.sum(np.abs(pulse)**2))

        return pulse

    # -------------------------------------
    # SYNTHETIC ECHO GENERATION
    # -------------------------------------

    def generate_echoes(self, target_states):
        cfg = self.config

        rng = np.random.default_rng()

        received = np.zeros(
            (cfg.pulse_count, self.sample_count),
            dtype=np.complex128
        )

        # Complex Gaussian background noise
        noise = (
            rng.normal(
                0,
                cfg.noise_level / np.sqrt(2),
                received.shape
            )
            +
            1j * rng.normal(
                0,
                cfg.noise_level / np.sqrt(2),
                received.shape
            )
        )

        received += noise

        # Simulated stationary clutter
        clutter_bin = int(
            2 * 50.0 * cfg.sample_rate
            / cfg.speed_of_light
        )

        if (
            clutter_bin + self.pulse_samples
            < self.sample_count
        ):
            clutter = (
                rng.normal(0, 1)
                + 1j * rng.normal(0, 1)
            )

            received[
                :,
                clutter_bin:
                clutter_bin + self.pulse_samples
            ] += (
                self.pulse
                * cfg.clutter_level
                * clutter
            )

        # Add each simulated target echo
        for target in target_states:

            distance = float(target["range"])
            radial_velocity = float(
                target["radial_velocity"]
            )

            delay_samples = int(round(
                2 * distance * cfg.sample_rate
                / cfg.speed_of_light
            ))

            end_sample = (
                delay_samples + self.pulse_samples
            )

            if end_sample >= self.sample_count:
                continue

            # Simplified range-dependent attenuation
            amplitude = 1.0 / (
                1.0 + (distance / 500.0)**2
            )

            doppler_frequency = (
                2 * radial_velocity
                * cfg.carrier_frequency
                / cfg.speed_of_light
            )

            for pulse_index in range(cfg.pulse_count):

                slow_time = pulse_index * cfg.pri

                doppler_phase = (
                    2 * np.pi
                    * doppler_frequency
                    * slow_time
                )

                echo = (
                    amplitude
                    * self.pulse
                    * np.exp(1j * doppler_phase)
                )

                received[
                    pulse_index,
                    delay_samples:end_sample
                ] += echo

        return received

    # -------------------------------------
    # MATCHED FILTER / RANGE PROCESSING
    # -------------------------------------

    def range_processing(self, received):
        compressed = []

        pulse_length = len(self.pulse)

        for received_pulse in received:

            correlation = np.correlate(
                received_pulse,
                self.pulse,
                mode="full"
            )

            range_profile = correlation[
                pulse_length - 1:
                pulse_length - 1 + self.sample_count
            ]

            compressed.append(range_profile)

        return np.asarray(compressed)

    # -------------------------------------
    # RANGE-DOPPLER PROCESSING
    # -------------------------------------

    def doppler_processing(self, compressed):

        window = np.hanning(
            self.config.pulse_count
        )

        windowed = compressed * window[:, None]

        doppler_map = np.fft.fftshift(
            np.fft.fft(
                windowed,
                axis=0
            ),
            axes=0
        )

        return doppler_map

    # -------------------------------------
    # DETECTION
    # -------------------------------------

    def detect_targets(self, compressed, doppler_map):

        cfg = self.config

        range_profile = np.mean(
            np.abs(compressed),
            axis=0
        )

        noise_floor = np.median(range_profile)

        threshold = (
            noise_floor
            * cfg.detection_threshold_factor
        )

        detections = []

        # Ignore the very first range bins
        # and avoid the end of the sampled buffer
        for index in range(2, len(range_profile) - 1):

            value = range_profile[index]

            is_peak = (
                value > threshold
                and value >= range_profile[index - 1]
                and value > range_profile[index + 1]
            )

            if not is_peak:
                continue

            distance = (
                index
                * cfg.speed_of_light
                / (2 * cfg.sample_rate)
            )

            # Estimate Doppler at this range bin
            slow_time_signal = compressed[:, index]

            spectrum = np.fft.fftshift(
                np.fft.fft(
                    slow_time_signal * np.hanning(
                        cfg.pulse_count
                    )
                )
            )

            doppler_index = int(
                np.argmax(np.abs(spectrum))
            )

            doppler_frequencies = np.fft.fftshift(
                np.fft.fftfreq(
                    cfg.pulse_count,
                    d=cfg.pri
                )
            )

            doppler_frequency = (
                doppler_frequencies[doppler_index]
            )

            radial_velocity = (
                doppler_frequency
                * cfg.speed_of_light
                / (2 * cfg.carrier_frequency)
            )

            detections.append({
                "range_m": float(distance),
                "radial_velocity_mps": float(
                    radial_velocity
                ),
                "signal_strength": float(value)
            })

        return detections

    # -------------------------------------
    # COMPLETE RADAR PROCESSING CYCLE
    # -------------------------------------

    def process_scan(self, target_states):

        received = self.generate_echoes(
            target_states
        )

        compressed = self.range_processing(
            received
        )

        doppler_map = self.doppler_processing(
            compressed
        )

        detections = self.detect_targets(
            compressed,
            doppler_map
        )

        return {
            "received_signal": received,
            "range_profiles": compressed,
            "doppler_map": doppler_map,
            "detections": detections
        }


# -----------------------------------------
# STANDALONE TEST
# -----------------------------------------

if __name__ == "__main__":

    radar = SyntheticRadar()

    test_targets = [
        {
            "name": "TARGET-01",
            "range": 250.0,
            "bearing": 45.0,
            "radial_velocity": -2.0
        },
        {
            "name": "TARGET-02",
            "range": 500.0,
            "bearing": 180.0,
            "radial_velocity": 1.0
        },
        {
            "name": "TARGET-03",
            "range": 750.0,
            "bearing": 270.0,
            "radial_velocity": -0.5
        }
    ]

    print("\nSYNTHETIC PULSED RADAR TEST")
    print("-" * 45)

    results = radar.process_scan(test_targets)

    print(
        "Received signal shape:",
        results["received_signal"].shape
    )

    print(
        "Range profile shape:",
        results["range_profiles"].shape
    )

    print(
        "Doppler map shape:",
        results["doppler_map"].shape
    )

    print("\nDETECTED ECHOES")
    print("-" * 45)

    for index, detection in enumerate(
        results["detections"],
        start=1
    ):
        print(
            f"Detection {index}: "
            f"Range={detection['range_m']:.1f} m | "
            f"Radial velocity="
            f"{detection['radial_velocity_mps']:.2f} m/s | "
            f"Strength="
            f"{detection['signal_strength']:.3f}"
        )

    print("-" * 45)
    print("RADAR PROCESSING TEST COMPLETE")
