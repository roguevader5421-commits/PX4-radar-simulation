import tkinter as tk
from tkinter import ttk, messagebox
import csv
from pathlib import Path

from interception_simulator import InterceptionSimulator

simulator = InterceptionSimulator()

targets = [
    {
        "track_id": "TRK-001",
        "range": 250.0,
        "bearing": 45.0,
        "status": "CONFIRMED",
        "hits": 5
    },
    {
        "track_id": "TRK-002",
        "range": 500.0,
        "bearing": 180.0,
        "status": "TENTATIVE",
        "hits": 1
    },
    {
        "track_id": "TRK-003",
        "range": 750.0,
        "bearing": 270.0,
        "status": "CONFIRMED",
        "hits": 6
    }
]

root = tk.Tk()
root.title("C-UAS | Offline Interception Scenario Simulator")
root.geometry("1000x720")
root.minsize(850, 650)
root.configure(bg="#101820")

style = ttk.Style()
style.theme_use("clam")
style.configure(
    "Treeview",
    background="#1d2a35",
    foreground="white",
    fieldbackground="#1d2a35",
    rowheight=30
)
style.configure(
    "Treeview.Heading",
    background="#263746",
    foreground="white"
)

tk.Label(
    root,
    text="INTERCEPTION SCENARIO SIMULATOR",
    font=("Arial", 20, "bold"),
    fg="#58d6a5",
    bg="#101820"
).pack(pady=15)

tk.Label(
    root,
    text="OFFLINE EDUCATIONAL SIMULATION | NO PHYSICAL CONTROL",
    font=("Arial", 10, "bold"),
    fg="#f0c674",
    bg="#101820"
).pack(pady=3)

columns = ("Track", "Range", "Bearing", "Status", "Assessment")

table = ttk.Treeview(
    root,
    columns=columns,
    show="headings",
    height=5
)

for col in columns:
    table.heading(col, text=col)
    table.column(col, width=170, anchor="center")

table.pack(padx=20, pady=15, fill="x")

for target in targets:
    assessment = simulator.assess_track(target)

    table.insert(
        "",
        "end",
        values=(
            target["track_id"],
            f'{target["range"]:.1f} m',
            f'{target["bearing"]:.1f}°',
            target["status"],
            assessment["assessment"]
        )
    )

selected = tk.StringVar(value="TRK-001")
current_assessment = None

selection_frame = tk.Frame(root, bg="#101820")
selection_frame.pack(pady=8)

tk.Label(
    selection_frame,
    text="Select synthetic track:",
    fg="white",
    bg="#101820"
).pack(side="left", padx=8)

selector = ttk.Combobox(
    selection_frame,
    textvariable=selected,
    values=[t["track_id"] for t in targets],
    state="readonly",
    width=18
)
selector.pack(side="left")

status_label = tk.Label(
    root,
    text="Select a track and assess its scenario.",
    fg="#58d6a5",
    bg="#101820",
    font=("Arial", 11, "bold")
)
status_label.pack(pady=10)

button_frame = tk.Frame(root, bg="#101820")
button_frame.pack(pady=10)

history = tk.Text(
    root,
    height=11,
    bg="#1d2a35",
    fg="white",
    font=("Consolas", 9)
)
history.pack(padx=20, pady=10, fill="both", expand=True)


def load_history():
    path = Path("logs/interception_events.csv")

    if not path.exists():
        return

    with path.open(newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            history.insert(
                "end",
                f'{row["timestamp"]} | '
                f'{row["track_id"]} | '
                f'{row["event"]} | '
                f'{row["assessment"]} | '
                f'{row["outcome"]}\n'
            )

    history.see("end")


def get_track():
    return next(
        t for t in targets
        if t["track_id"] == selected.get()
    )


def assess():
    global current_assessment

    current_assessment = simulator.assess_track(get_track())

    status_label.config(
        text=(
            f'{current_assessment["assessment"]}: '
            f'{current_assessment["reason"]}'
        )
    )

    eligible = current_assessment["assessment"] == "READY"

    success_button.config(state="normal" if eligible else "disabled")
    failure_button.config(state="normal" if eligible else "disabled")

    refresh_history()


def record(outcome):
    try:
        result = simulator.record_scenario(
            get_track(),
            outcome
        )

        status_label.config(
            text=f'RECORDED: {result["outcome"]}'
        )

        refresh_history()

    except ValueError as error:
        messagebox.showwarning(
            "Scenario not eligible",
            str(error)
        )


def refresh_history():
    history.delete("1.0", "end")
    load_history()


tk.Button(
    button_frame,
    text="ASSESS SCENARIO",
    command=assess,
    bg="#267a61",
    fg="white",
    font=("Arial", 10, "bold"),
    padx=12
).pack(side="left", padx=7)

success_button = tk.Button(
    button_frame,
    text="SIMULATE SUCCESS",
    command=lambda: record("SIMULATED SUCCESS"),
    bg="#267a61",
    fg="white",
    font=("Arial", 10, "bold"),
    padx=12,
    state="disabled"
)
success_button.pack(side="left", padx=7)

failure_button = tk.Button(
    button_frame,
    text="SIMULATE FAILURE",
    command=lambda: record("SIMULATED FAILURE"),
    bg="#9b4141",
    fg="white",
    font=("Arial", 10, "bold"),
    padx=12,
    state="disabled"
)
failure_button.pack(side="left", padx=7)

load_history()

selector.bind("<<ComboboxSelected>>", lambda event: (
    status_label.config(text="Please assess the selected track."),
    success_button.config(state="disabled"),
    failure_button.config(state="disabled")
))

root.mainloop()
