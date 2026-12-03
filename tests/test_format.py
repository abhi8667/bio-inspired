import unittest

from dna_lab.format import BASES, header


class FormatTests(unittest.TestCase):
    def test_mapping_example(self):
        self.assertEqual(bytes(BASES[(0x1B >> shift) & 3] for shift in (6, 4, 2, 0)), b"ACGT")

    def test_canonical_header(self):
        self.assertEqual(header("x.txt", 4, b"\x01"), b'[1,"x.txt",4,"01"]')
