from dataclasses import replace
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from dna_lab.engine import encrypt
from dna_lab.recovery import indices_for, mutated, preset, recover, substitutions
from dna_lab.vault import Vault


class VaultTests(unittest.TestCase):
    def test_reopen_duplicate_names(self):
        key = bytes(32)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "vault.db"
            vault = Vault(path)
            ids = [vault.save(encrypt("test.txt", text, key)) for text in (b"one", b"two")]
            reopened = Vault(path)
            self.assertEqual(len(reopened.list()), 2)
            self.assertEqual([recover(reopened.open(i), key).data for i in ids], [b"one", b"two"])
            with patch("dna_lab.vault.keyring.get_password", return_value=None):
                with self.assertRaises(LookupError):
                    reopened.key(setup=True)


class RecoveryTests(unittest.TestCase):
    def test_presets(self):
        key = bytes(32)
        original = b"recover me"
        entry = encrypt("test.txt", original, key)
        indices = indices_for(entry, key)
        for mode, status in (("single", "verified"), ("wrong", "authentication_failed"), ("split", "unresolved")):
            edits = preset(entry, indices, mode)
            result = recover(entry, key, mutated(entry.sequence, edits))
            self.assertEqual(result.status, status)
            self.assertEqual(result.data, original if status == "verified" else None)
        self.assertEqual(recover(entry, key).data, original)

    def test_integrity(self):
        key = bytes(32)
        entry = encrypt("test.txt", b"authenticated", key)
        for changed in (
            replace(entry, name="other.txt"),
            replace(entry, nonce=bytes(12)),
            replace(entry, tag=bytes(16)),
        ):
            self.assertEqual(recover(changed, key).status, "authentication_failed")
        self.assertIsNone(recover(entry, bytes([1]) * 32).data)

    def test_seed_and_invalid_count(self):
        sequence = b"ACGT" * 20
        first = substitutions(sequence, 12, 42)
        self.assertEqual(first, substitutions(sequence, 12, 42))
        self.assertEqual(len(first), 12)
        self.assertTrue(all(sequence[i] != base for i, base in first.items()))
        with self.assertRaises(ValueError):
            substitutions(sequence, 81, 42)
