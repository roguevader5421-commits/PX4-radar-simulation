
import numpy as np
import matplotlib
matplotlib.use("QtAgg")

import matplotlib.pyplot as plt

from radar_engine import SyntheticRadar


# -----------------------------------------
# RADAR VISUALIZATION CONFIGURATION
# -----------------------------------------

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


# -----------------------------------------
# RUN RADAR PROCESSING
# -----------------------------------------

print("Running synthetic radar scan...")

results = radar.process_scan(test_targets)

doppler_map = results["doppler_map"]
detections = results["detections"]

cfg = radar.config

print("Radar scan complete.")
print("Detected echoes:", len(detections))


# -----------------------------------------
# CONVERT TO DECIBELS
# -----------------------------------------

magnitude = np.abs(doppler_map)

magnitude_db = 20 * np.log10(
    magnitude / (np.max(magnitude) + 1e-12) + 1e-12
)


# -----------------------------------------
# CALCULATE DISPLAY AXES
# -----------------------------------------

range_axis = (
    np.arange(radar.sample_count)
    * cfg.speed_of_light
    / (2 * cfg.sample_rate)
)

doppler_axis = np.fft.fftshift(
    np.fft.fftfreq(
        cfg.pulse_count,
        d=cfg.pri
    )
)

velocity_axis = (
    doppler_axis
    * cfg.speed_of_light
    / (2 * cfg.carrier_frequency)
)


# -----------------------------------------
# CREATE FIGURE
# -----------------------------------------

plt.style.use("dark_background")

fig, (ax1, ax2) = plt.subplots(
    2,
    1,
    figsize=(12, 9),
    gridspec_kw={"height_ratios": [3, 1]}
)

fig.patch.set_facecolor("#020b08")

fig.suptitle(
    "SYNTHETIC RADAR | RANGE-DOPPLER ANALYSIS",
    color="lime",
    fontsize=15
)


# -----------------------------------------
# RANGE-DOPPLER HEATMAP
# -----------------------------------------

image = ax1.imshow(
    magnitude_db,
    aspect="auto",
    origin="lower",
    extent=[
        range_axis[0],
        range_axis[-1],
        velocity_axis[0],
        velocity_axis[-1]
    ],
    cmap="turbo",
    vmin=-45,
    vmax=0,
    interpolation="nearest"
)

ax1.set_title(
    "Range-Doppler Map",
    color="lime"
)

ax1.set_xlabel("Range (metres)")
ax1.set_ylabel("Radial velocity (m/s)")

ax1.set_xlim(0, 1000)
ax1.set_ylim(-10, 10)

ax1.grid(
    True,
    alpha=0.2
)

colorbar = fig.colorbar(
    image,
    ax=ax1,
    pad=0.02
)

colorbar.set_label(
    "Relative echo strength (dB)"
)


# -----------------------------------------
# OVERLAY DETECTED TARGETS
# -----------------------------------------

if detections:

    detected_ranges = [
        item["range_m"] for item in detections
    ]

    detected_velocities = [
        item["radial_velocity_mps"]
        for item in detections
    ]

    ax1.scatter(
        detected_ranges,
        detected_velocities,
        marker="x",
        color="white",
        s=100,
        linewidths=2,
        label="Detected echoes"
    )

    ax1.legend(loc="upper right")


# -----------------------------------------
# RANGE PROFILE
# -----------------------------------------

range_profile = np.mean(
    np.abs(results["range_profiles"]),
    axis=0
)

range_profile_db = 20 * np.log10(
    range_profile / (np.max(range_profile) + 1e-12)
    + 1e-12
)

ax2.plot(
    range_axis,
    range_profile_db,
    color="lime",
    linewidth=1
)

ax2.set_title(
    "Average Range Profile",
    color="lime"
)

ax2.set_xlabel("Range (metres)")
ax2.set_ylabel("Relative strength (dB)")

ax2.set_xlim(0, 1000)
ax2.set_ylim(-60, 5)

ax2.grid(
    True,
    alpha=0.25
)


# -----------------------------------------
# PRINT DETECTIONS
# -----------------------------------------

print("\nDETECTED TARGETS")
print("-" * 55)

for index, detection in enumerate(detections, 1):

    print(
        f"Target {index}: "
        f"Range = {detection['range_m']:.1f} m | "
        f"Velocity = "
        f"{detection['radial_velocity_mps']:.2f} m/s"
    )

print("-" * 55)

plt.tight_layout()

plt.show()
