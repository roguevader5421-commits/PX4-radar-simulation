from interception_simulator import InterceptionSimulator

simulator = InterceptionSimulator()

confirmed_track = {
    "track_id": "TRK-001",
    "range": 250.0,
    "bearing": 45.0,
    "status": "CONFIRMED",
    "hits": 5
}

unconfirmed_track = {
    "track_id": "TRK-002",
    "range": 500.0,
    "bearing": 180.0,
    "status": "TENTATIVE",
    "hits": 1
}

print("\nINTERCEPTION SIMULATION TEST")
print("=" * 40)

print("\nTEST 1: Confirmed synthetic track")
print(simulator.assess_track(confirmed_track))

print("\nTEST 2: Unconfirmed synthetic track")
print(simulator.assess_track(unconfirmed_track))

print("\nTEST 3: Record fictional outcome")
result = simulator.record_scenario(
    confirmed_track,
    "SIMULATED SUCCESS"
)
print(result)

print("\nTEST 4: Scenario history")
print(simulator.get_scenarios())

print("\nTEST COMPLETED")
