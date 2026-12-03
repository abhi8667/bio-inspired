import unittest

from dna_lab.engine import decode, decrypt, derive, encode, encrypt, order, trace, transform, vote
from dna_lab.format import SHUFFLE_LABEL


class EngineTests(unittest.TestCase):
    def test_codec(self):
        data = bytes(range(256))
        self.assertEqual(decode(encode(data)), data)
        for invalid in (b"AAA", b"AAAX"):
            with self.assertRaises(ValueError):
                decode(invalid)

    def test_shuffle_and_tails(self):
        key = bytes(32)
        self.assertEqual(list(order(12, key)), [3, 1, 0, 2])
        self.assertNotEqual(order(96, key), order(96, bytes([1]) * 32))
        for length in range(21, 24):
            source = b"ACGTACGTACGTACGTACGTACG"[:length]
            indices = order(length, key)
            stored = transform(source, indices)
            self.assertEqual(transform(stored, indices, inverse=True), source)
            for position, base in enumerate(stored):
                byte, copy, pair = trace(position, length, indices)
                self.assertEqual(base, source[byte * 12 + copy * 4 + pair:][:1].translate(bytes.maketrans(b"ACGT", b"TGCA"))[0])

    def test_file_round_trip(self):
        key = bytes(32)
        original = bytes(range(256))
        entry = encrypt("sample.txt", original, key)
        indices = order(len(entry.sequence), derive(key, entry.salt, SHUFFLE_LABEL))
        coded = decode(transform(entry.sequence, indices, inverse=True))
        ciphertext = bytes(vote(*coded[i:i + 3]) for i in range(0, len(coded), 3))
        self.assertEqual(decrypt(entry, ciphertext, key), original)
