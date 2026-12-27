import unittest

from asterix.cat062 import encode_cat062, decode_cat062


class TestCAT062(unittest.TestCase):

    def setUp(self):
        self.track = {
            "track_id": "TRK-001",
            "range": 250.0,
            "bearing": 45.0,
            "radial_velocity": -2.0,
            "confirmed": True,
            "status": "CONFIRMED",
        }

    def test_category(self):
        message = encode_cat062(self.track)
        self.assertEqual(message[0], 62)

    def test_message_length(self):
        message = encode_cat062(self.track)
        declared = int.from_bytes(message[1:3], "big")
        self.assertEqual(declared, len(message))

    def test_track_number(self):
        decoded = decode_cat062(encode_cat062(self.track))
        self.assertEqual(decoded["track_number"], 1)

    def test_track_position(self):
        decoded = decode_cat062(encode_cat062(self.track))
        self.assertAlmostEqual(decoded["x_m"], 176.8, delta=0.5)
        self.assertAlmostEqual(decoded["y_m"], 176.8, delta=0.5)

    def test_track_velocity(self):
        decoded = decode_cat062(encode_cat062(self.track))
        self.assertAlmostEqual(decoded["vx_mps"], -1.5)
        self.assertAlmostEqual(decoded["vy_mps"], -1.5)

    def test_simulated_flag(self):
        decoded = decode_cat062(encode_cat062(self.track))
        self.assertTrue(decoded["simulated"])

    def test_confirmed_track(self):
        decoded = decode_cat062(encode_cat062(self.track))
        self.assertTrue(decoded["confirmed"])
        self.assertFalse(decoded["tentative"])

    def test_tentative_track(self):
        self.track["confirmed"] = False
        decoded = decode_cat062(encode_cat062(self.track))
        self.assertTrue(decoded["tentative"])

    def test_invalid_category(self):
        message = bytearray(encode_cat062(self.track))
        message[0] = 48

        with self.assertRaises(ValueError):
            decode_cat062(bytes(message))

    def test_invalid_track_id(self):
        self.track["track_id"] = "INVALID"

        with self.assertRaises(ValueError):
            encode_cat062(self.track)


if __name__ == "__main__":
    unittest.main(verbosity=2)
