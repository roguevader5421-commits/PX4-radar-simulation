import json
from pathlib import Path
import matplotlib.pyplot as plt

BASE = Path(__file__).resolve().parent
LOGS = BASE / "logs"

with (LOGS / "consolidated_report.json").open() as f:
    report = json.load(f)

security = report["latest_security_receiver_session"]
radar = report["radar_historical_log"]
asterix = report["asterix_historical_log"]

# Security event graph
labels = [
    "Authenticated",
    "HMAC failures",
    "Replay rejected",
    "Invalid ASTERIX"
]

values = [
    security["authenticated"],
    security["hmac_failures"],
    security["replay_rejected"],
    security["invalid_asterix"]
]

plt.figure(figsize=(9, 5))
bars = plt.bar(labels, values)

plt.title("Latest Security Receiver Session")
plt.ylabel("Number of packets")
plt.xlabel("Security test category")
plt.grid(axis="y", alpha=0.3)

for bar, value in zip(bars, values):
    plt.text(
        bar.get_x() + bar.get_width() / 2,
        bar.get_height() + 0.05,
        str(value),
        ha="center"
    )

plt.tight_layout()
plt.savefig(LOGS / "security_performance.png", dpi=200)
plt.close()

# Historical message graph
labels = ["CAT048", "CAT062"]
values = [
    asterix["cat048_messages"],
    asterix["cat062_messages"]
]

plt.figure(figsize=(7, 5))
bars = plt.bar(labels, values)

plt.title("Historical ASTERIX UDP Messages")
plt.ylabel("Number of logged messages")
plt.grid(axis="y", alpha=0.3)

for bar, value in zip(bars, values):
    plt.text(
        bar.get_x() + bar.get_width() / 2,
        bar.get_height() + 0.05,
        str(value),
        ha="center"
    )

plt.tight_layout()
plt.savefig(LOGS / "asterix_message_summary.png", dpi=200)
plt.close()

print("Performance graphs generated successfully.")
print("Radar events:", radar["total_events"])
print("Unique tracks:", radar["unique_new_tracks"])
print("CAT048:", asterix["cat048_messages"])
print("CAT062:", asterix["cat062_messages"])
print("Saved:")
print(LOGS / "security_performance.png")
print(LOGS / "asterix_message_summary.png")
