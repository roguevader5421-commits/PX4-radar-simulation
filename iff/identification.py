
import time
from dataclasses import dataclass


@dataclass
class IFFRecord:
    category: str
    response_valid: bool
    response_consistent: bool
    description: str


class SyntheticIFF:
    """
    Educational IFF-style identification simulation.

    This is not a real military IFF protocol.
    It generates simulated identification responses only.
    """

    def __init__(self):

        # Demonstration scenario:
        # These assignments are deliberately simulated.

        self.simulated_records = {
            "TRK-001": IFFRecord(
                category="FRIEND",
                response_valid=True,
                response_consistent=True,
                description="Valid simulated friendly response"
            ),

            "TRK-002": IFFRecord(
                category="UNKNOWN",
                response_valid=False,
                response_consistent=False,
                description="No simulated identification response"
            ),

            "TRK-003": IFFRecord(
                category="UNTRUSTED",
                response_valid=False,
                response_consistent=False,
                description="Simulated invalid identification response"
            )
        }

        self.results = {}

    def identify(self, track_id):

        record = self.simulated_records.get(track_id)

        if record is None:

            result = {
                "track_id": track_id,
                "category": "UNKNOWN",
                "description": "No identification record available",
                "timestamp": time.time()
            }

        elif record.category == "FRIEND":

            result = {
                "track_id": track_id,
                "category": "FRIEND",
                "description": record.description,
                "timestamp": time.time()
            }

        elif record.category == "UNTRUSTED":

            result = {
                "track_id": track_id,
                "category": "UNTRUSTED",
                "description": record.description,
                "timestamp": time.time()
            }

        else:

            result = {
                "track_id": track_id,
                "category": "UNKNOWN",
                "description": record.description,
                "timestamp": time.time()
            }

        self.results[track_id] = result

        return result

    def identify_tracks(self, tracks):

        output = []

        for track in tracks:

            result = self.identify(
                track["track_id"]
            )

            output.append({
                **track,
                "iff": result["category"],
                "iff_description": result["description"]
            })

        return output

    def get_result(self, track_id):

        return self.results.get(track_id)


# -----------------------------------------
# STANDALONE TEST
# -----------------------------------------

if __name__ == "__main__":

    iff = SyntheticIFF()

    test_track_ids = [
        "TRK-001",
        "TRK-002",
        "TRK-003",
        "TRK-004"
    ]

    print("\nSYNTHETIC IFF IDENTIFICATION TEST")
    print("=" * 60)

    for track_id in test_track_ids:

        result = iff.identify(track_id)

        print(
            f'{result["track_id"]} | '
            f'{result["category"]} | '
            f'{result["description"]}'
        )

    print("=" * 60)
    print("IFF SIMULATION TEST COMPLETE")
