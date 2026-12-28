# Integrated AI-Based Counter-UAS Radar Simulation

**A laptop-based research and simulation platform combining synthetic radar processing, multi-target tracking, PX4 SITL telemetry, ASTERIX communication, and defensive security testing.**

## Project Overview

This project explores the software architecture of a Counter-Unmanned Aircraft System (C-UAS) through an integrated, laptop-based simulation environment.

The platform combines synthetic radar signal processing, target detection and tracking, educational IFF-style identification, PX4 Software-in-the-Loop (SITL) telemetry, selected ASTERIX message encoding and decoding, and defensive communication-security demonstrations.

The primary software integration brings together the radar simulation and PX4 SITL components. Separate hardware demonstrations are documented as independent project components.

**Project scope:** Academic research, simulation, and defensive software testing. The platform does not control, interfere with, or physically neutralize real aircraft.

## Key Features

- Synthetic radar signal generation with simulated echoes, noise, and clutter.
- Matched-filter-based range processing and Doppler analysis.
- Simulated target detection and range estimation.
- Multi-target tracking using an alpha-beta filtering approach.
- Educational FRIEND, UNKNOWN, and UNTRUSTED target classifications.
- PX4 SITL telemetry integration through MAVLink.
- Integrated Python radar monitoring dashboard.
- Selected ASTERIX CAT048 and CAT062 message encoding and decoding.
- Local UDP communication between software components.
- HMAC-SHA256 message-integrity demonstration.
- Sequence-number-based replay detection.
- Unexpected MAVLink source-ID monitoring.
- Offline packet omission, delay, corruption, and replay tests.
- Offline interception geometry and scenario-outcome simulation.
- Wireshark packet capture and communication analysis.

## System Architecture

The integrated software platform consists of the following main components:

1. **Synthetic Radar Engine:** Generates simulated radar signals and performs signal processing and detection.
2. **Target Tracking Engine:** Maintains simulated tracks using an alpha-beta filtering approach.
3. **IFF-Style Identification:** Assigns educational simulated identification labels.
4. **PX4 SITL Integration:** Receives simulated flight telemetry through MAVLink.
5. **Integrated Dashboard:** Presents radar detections, tracks, identification, telemetry, and simulation status.
6. **ASTERIX Communication Layer:** Encodes and decodes selected CAT048 and CAT062 data items.
7. **Communication Security Demonstration:** Uses HMAC verification and sequence numbers to demonstrate message-integrity and replay checks.
8. **Offline Scenario Simulator:** Evaluates simulated interception scenarios mathematically without controlling physical systems.

### Architecture Diagram

```mermaid
flowchart TD
    A[Synthetic Radar Engine] --> B[Target Detection]
    B --> C[Multi-Target Tracker]
    C --> D[Simulated IFF]
    C --> E[ASTERIX CAT062]
    A --> F[ASTERIX CAT048]
    G[PX4 SITL] --> H[MAVLink Telemetry]
    H --> I[Integrated Dashboard]
    D --> I
    C --> I
    F --> J[UDP Communication]
    E --> J
    J --> K[HMAC and Replay Tests]
    K --> L[Wireshark Analysis]
    I --> M[Offline Scenario Simulation]
```

### Project Integration Scope

The main software integration combines Projects 2 and 3.

- **Project 2:** Synthetic radar processing, target tracking, IFF-style identification, ASTERIX communication, and security demonstrations.
- **Project 3:** PX4 SITL, MAVLink telemetry, dashboard integration, and network analysis.
- **Project 1:** Separate AI-based drone-detection hardware demonstration.
- **Project 4:** Separate ESP32 and nRF24L01 communication hardware demonstration.

Projects 1 and 4 are independent hardware demonstrations and are not physically connected to the laptop-based software platform.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python 3.12 | Application development |
| NumPy | Numerical and signal processing |
| Matplotlib | Radar visualization |
| pymavlink | MAVLink communication |
| PX4 SITL | Flight simulation |
| Gazebo Harmonic | Simulation environment |
| QGroundControl | Flight telemetry monitoring |
| ASTERIX | Surveillance message format demonstration |
| UDP sockets | Local data communication |
| HMAC-SHA256 | Message-integrity demonstration |
| Wireshark | Network traffic analysis |
| Ubuntu 24.04 / WSL 2 | Development environment |
| Docker Desktop | Development environment support |

## Repository Structure

```text
PX4-Radar-Simulation/
│
├── asterix/
│   ├── cat048.py
│   ├── cat062.py
│   ├── security.py
│   ├── secure_radar_sender.py
│   ├── secure_udp_receiver.py
│   ├── secure_udp_sender.py
│   ├── udp_radar_sender.py
│   ├── udp_receiver.py
│   ├── udp_sender.py
│   ├── fault_test.py
│   ├── integration_test.py
│   ├── security_test_sender.py
│   └── tests/
│
├── iff/
│   └── identification.py
│
├── radar_engine.py
├── target_tracker.py
├── target_tracker_engine.py
├── radar_integrated.py
├── radar_display.py
├── radar_visualizer.py
├── px4_receiver.py
├── interception_simulator.py
├── interception_display.py
├── test_interception.py
├── source_monitor_test.py
├── consolidated_report.py
├── generate_performance_graph.py
├── requirements.txt
└── README.md
```

## Installation and Setup

### Prerequisites

- Ubuntu 24.04 or a compatible Linux environment.
- Python 3.12.
- Git.
- PX4 Autopilot and its compatible Gazebo Harmonic environment for SITL integration.
- QGroundControl for optional telemetry monitoring.

### 1. Clone the repository

```bash
git clone https://github.com/roguevader5421-commits/PX4-radar-simulation.git
cd PX4-radar-simulation
```

### 2. Create a Python virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

## Running the Simulation

### 1. Start PX4 SITL

In a separate Ubuntu terminal:

```bash
cd ~/PX4-Autopilot

GIT_SUBMODULES_ARE_EVIL=1 GZ_DISTRO=harmonic HEADLESS=1 make -j2 px4_sitl gz_x500
```

At the PX4 `pxh>` prompt, start the local MAVLink telemetry stream:

```text
mavlink start -u 14600 -o 14601 -t 127.0.0.1 -m onboard -r 100000
```

### 2. Start the integrated radar dashboard

In another Ubuntu terminal:

```bash
cd ~/PX4-Radar-Simulation
source .venv/bin/activate
python radar_integrated.py
```

The dashboard receives PX4 telemetry separately from the synthetic radar target simulation.

## Project Visuals
### PX4 SITL — Gazebo Harmonic

Gazebo Harmonic simulation environment running the PX4 X500 vehicle model in a virtual world.

![PX4 SITL running in Gazebo Harmonic](docs/images/gazebo-px4-sitl.png)

### Synthetic Radar — Range-Doppler Analysis

Synthetic radar processing visualization showing detected echoes in the range-Doppler map and the corresponding average range profile.

![Synthetic radar range-Doppler analysis](docs/images/synthetic-radar-range-doppler.png)

### Offline Interception Scenario Simulator

Educational offline scenario assessment interface demonstrating synthetic track status, eligibility checks, and simulated outcomes. No physical control or real-world interception is performed.

![Offline interception scenario simulator](docs/images/offline-scenario-simulator.png)
### Integrated PX4 SITL and Synthetic Radar Dashboard

The dashboard combines PX4 SITL telemetry with synthetic radar detections, multi-target tracking, educational IFF classification, security monitoring, and offline scenario assessment. QGroundControl is shown alongside the dashboard.

![Integrated PX4 SITL and synthetic radar dashboard](docs/images/radar-dashboard-qgc.webp.png)

### ASTERIX UDP Communication — Wireshark

Wireshark capture showing local UDP communication for the standard ASTERIX stream (port 50050) and the secured demonstration stream (port 50051).

![ASTERIX UDP communication capture in Wireshark](docs/images/wireshark-asterix-udp.webp.png)

### Security Performance

![Security performance analysis](docs/images/security_performance.png)

### ASTERIX Message Summary

![ASTERIX message summary](docs/images/asterix_message_summary.png)

## Testing and Validation

### ASTERIX Unit Tests

Run:

```bash
python -m unittest discover -s asterix/tests -v
```

Recorded result:

| Test category | Tests passed |
|---|---:|
| CAT048 | 8 |
| CAT062 | 10 |
| **Total** | **18 / 18** |

These tests validate the implemented encoding and decoding functions. Independent interoperability testing against a separate ASTERIX implementation remains future work.

### Defensive Security Demonstrations

The software includes offline demonstrations of:

- HMAC message verification.
- Rejection of modified or incorrectly authenticated messages.
- Duplicate and older sequence-number rejection.
- Simulated packet omission and delay.
- Simulated communication corruption.
- Unexpected MAVLink source-ID monitoring.

A recorded communication fault test produced the following cumulative receiver counters:

| Metric | Recorded value |
|---|---:|
| Authenticated packets | 31 |
| HMAC failures | 3 |
| Replay rejections | 5 |
| CAT048 decoded | 19 |
| CAT062 decoded | 12 |
| Invalid ASTERIX messages | 0 |
| Unknown categories | 0 |

These are recorded demonstration counters, not a controlled benchmark or proof of production-grade security.

### Network Analysis

Wireshark and tcpdump were used to capture local UDP traffic for:

- PX4 MAVLink telemetry.
- Normal ASTERIX communication.
- HMAC-protected demonstration messages.

The captures were used to inspect packet flow, UDP ports, and message payload sizes.

## Security Design and Limitations

- HMAC-SHA256 demonstrates message-integrity verification.
- Sequence numbers support basic replay detection.
- Replay state is stored in memory and resets when the receiver restarts.
- The demonstration key is fixed and is not suitable for production.
- MAVLink source-ID monitoring is a basic allowlist check, not cryptographic sender authentication.
- Simulated packet omission and delay are not automatically detected in every case.
- The security demonstrations do not establish resistance to all network attacks.

## Technical Limitations

- Radar signals, echoes, noise, clutter, and target data are synthetically generated.
- Bearing is obtained from simulated target states rather than independently measured by the radar engine.
- PX4 SITL telemetry is displayed as a separate telemetry marker, not as an independently radar-detected target.
- IFF-style classifications are educational simulations, not real identification or authentication.
- ASTERIX support is limited to selected CAT048 and CAT062 data items.
- Full ASTERIX standard compliance has not been established.
- Interception outcomes are offline mathematical simulation results, not real-world engagement capabilities.
- Projects 1 and 4 remain separate hardware demonstrations.

## Future Improvements

- Independent validation of ASTERIX messages using another implementation.
- More comprehensive automated integration testing.
- Improved radar detection and tracking performance evaluation.
- Quantitative analysis of detection accuracy, false alarms, and tracking errors.
- Improved communication-security design and persistent replay-state handling.
- Expanded dashboard reporting and visualization.
- Additional technical documentation and reproducible test evidence.

## Intended Use

This project is intended for academic research, engineering education, simulation, and defensive software testing.

It is a laptop-based research simulation and is not an operational counter-drone defence system. It does not provide real-world drone detection, radio-frequency interference, unauthorized aircraft control, or physical neutralization capabilities.

## Author and Repository

**GitHub:** [roguevader5421-commits](https://github.com/roguevader5421-commits)

**Repository:** [PX4-Radar-Simulation](https://github.com/roguevader5421-commits/PX4-radar-simulation)

Contributions, technical feedback, and academic discussion are welcome.
