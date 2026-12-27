# Integrated AI-Based Counter-UAS Radar Simulation

## Project Overview

This project develops a laptop-based Counter-Unmanned Aircraft System (C-UAS) simulation combining synthetic radar processing, multi-target tracking, simulated identification, PX4 Software-in-the-Loop (SITL) telemetry, ASTERIX message encoding, and communication security demonstrations.

The project is intended for academic research, simulation, and defensive software testing. It does not control or neutralize real aircraft.

## Main Features

- Synthetic radar signal generation and processing.
- Simulated target detection and range estimation.
- Multi-target tracking using an alpha-beta tracking approach.
- Educational IFF-style FRIEND, UNKNOWN, and UNTRUSTED classification.
- PX4 SITL telemetry integration through MAVLink.
- Integrated Python radar monitoring dashboard.
- Limited ASTERIX CAT048 and CAT062 encoding and decoding.
- UDP communication between simulated components.
- HMAC-based message integrity demonstration.
- Replay detection using sequence numbers.
- Unexpected MAVLink source-ID monitoring.
- Simulated packet omission, delay, corruption, and replay tests.
- Offline interception geometry and outcome simulation.
- Wireshark packet capture and analysis.

## Technologies Used

- Python 3.12
- NumPy
- Matplotlib
- pymavlink
- PX4 SITL
- Gazebo Harmonic
- QGroundControl
- Ubuntu 24.04 through WSL 2
- Docker Desktop
- Wireshark
- UDP sockets
- HMAC-SHA256

## Project Architecture

The software integration consists of:

1. Synthetic radar engine.
2. Target tracking engine.
3. IFF-style identification module.
4. PX4 SITL and MAVLink telemetry.
5. Integrated radar monitoring dashboard.
6. ASTERIX CAT048 and CAT062 communication layer.
7. HMAC message integrity and replay-detection demonstration.
8. Offline interception simulation.

Projects 1 and 4 are separate hardware demonstrations. They are not physically integrated into the laptop-based software system.

## Repository Structure

- `radar_engine.py` — synthetic radar processing.
- `target_tracker.py` — simulated target definitions.
- `target_tracker_engine.py` — multi-target tracking.
- `radar_integrated.py` — integrated radar dashboard.
- `px4_receiver.py` — PX4 MAVLink receiver.
- `iff/` — educational target identification.
- `asterix/` — ASTERIX encoding, decoding, and UDP communication.
- `interception_simulator.py` — offline scenario simulation.
- `logs/` — recorded test evidence and graphs.
- `requirements.txt` — Python dependencies.

## Installation and Setup

### 1. Open the project directory

Run `cd ~/PX4-Radar-Simulation` in Ubuntu.

### 2. Activate the Python virtual environment

Run `source .venv/bin/activate`.

### 3. Install Python dependencies

Run `pip install -r requirements.txt`.

## Starting PX4 SITL

Open a separate Ubuntu terminal and run:

`cd ~/PX4-Autopilot`

Then start the simulator with:

`GIT_SUBMODULES_ARE_EVIL=1 GZ_DISTRO=harmonic HEADLESS=1 make -j2 px4_sitl gz_x500`

When PX4 reaches its `pxh>` prompt, start the telemetry stream with:

`mavlink start -u 14600 -o 14601 -t 127.0.0.1 -m onboard -r 100000`

## Starting the Integrated Dashboard

In another Ubuntu terminal, run:

`cd ~/PX4-Radar-Simulation`

`source .venv/bin/activate`

`python radar_integrated.py`

## Testing

Run the ASTERIX unit tests from the project directory with the virtual environment active:

`python -m unittest discover -s asterix/tests -v`

The test suite covers selected CAT048 and CAT062 encoding and decoding functions.

Additional offline tests demonstrate unexpected MAVLink source-ID detection, HMAC message-integrity verification, replay rejection, and simulated communication faults.

## Security Features and Limitations

- HMAC-SHA256 is used to demonstrate message integrity.
- Sequence numbers are used for basic replay detection.
- Unexpected MAVLink source IDs are monitored using a simple allowlist.
- The demonstration key is fixed and must not be used in production.
- Replay state is held in memory and resets when the receiver restarts.
- MAVLink source-ID monitoring is not cryptographic authentication.
- Simulated packet loss and delay are not automatically detected in every case.

## Intended Use

This project is for academic simulation and defensive software testing. It does not control, interfere with, or neutralize real aircraft.

## Technical Limitations

- Radar signals, echoes, and target data are synthetically generated for simulation.
- Target bearing is obtained from simulated target states rather than independently measured by the radar engine.
- PX4 SITL telemetry is displayed as a separate telemetry marker and is not treated as an independently radar-detected target.
- IFF-style FRIEND, UNKNOWN, and UNTRUSTED labels are educational simulated classifications.
- ASTERIX CAT048 and CAT062 implementations support selected data items and are not claimed to be fully compliant with every part of the standard.
- Interception results are offline mathematical simulation outcomes, not real-world interception capabilities.
- Projects 1 and 4 remain separate hardware demonstrations.
