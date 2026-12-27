import unittest

from asterix.cat048 import encode_cat048, decode_cat048


class TestCAT048(unittest.TestCase):

    def test_category(self):
        message = encode_cat048(250, 45)
        self.assertEqual(message[0], 48)

    def test_message_length(self):
        message = encode_cat048(250, 45)
        declared_length = int.from_bytes(message[1:3], "big")
        self.assertEqual(declared_length, len(message))

    def test_simulated_flag(self):
        message = encode_cat048(250, 45)
        decoded = decode_cat048(message)
        self.assertTrue(decoded["simulated"])

    def test_target_type(self):
        message = encode_cat048(250, 45)
        decoded = decode_cat048(message)
        self.assertEqual(decoded["target_type"], 1)

    def test_bearing(self):
        message = encode_cat048(250, 45)
        decoded = decode_cat048(message)
        self.assertAlmostEqual(decoded["bearing_deg"], 45, delta=0.01)

    def test_range_quantization(self):
        message = encode_cat048(250, 45)
        decoded = decode_cat048(message)
        self.assertAlmostEqual(decoded["range_m"], 250, delta=3.62)

    def test_invalid_bearing(self):
        with self.assertRaises(ValueError):
            encode_cat048(250, 360)

    def test_invalid_category(self):
        message = bytearray(encode_cat048(250, 45))
        message[0] = 62

        with self.assertRaises(ValueError):
            decode_cat048(bytes(message))


if __name__ == "__main__":
    unittest.main(verbosity=2)
