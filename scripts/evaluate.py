"""Evaluate exact recovery on a sample file or deterministic synthetic data."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import resource
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

from dna_lab.engine import decode, encrypt, trace, transform, vote
from dna_lab.recovery import indices_for, mutated, preset, recover, substitutions
from dna_lab.vault import Vault


def evaluate(name, data, random_runs):
    key = bytes(32)  # Evaluation fixtures only.
    start = perf_counter()
    encode_timings = {}
    entry = encrypt(name, data, key, timings=encode_timings)
    encode_seconds = perf_counter() - start
    indices = indices_for(entry, key)
    baseline = decode(transform(entry.sequence, indices, inverse=True))
    with TemporaryDirectory() as temp:
        path = Path(temp) / "evaluation.db"
        vault = Vault(path)
        initial = path.stat().st_size
        entry = vault.open(vault.save(entry))
        growth = path.stat().st_size - initial

    scenarios = [("clean", None, {})]
    scenarios.extend((mode, None, preset(entry, indices, mode)) for mode in ("single", "split", "wrong"))
    if random_runs:
        for rate in (0.0001, 0.001, 0.01):
            for seed in range(5):
                scenarios.append((f"random-{rate}", seed, substitutions(entry.sequence, round(len(entry.sequence) * rate), seed)))

    for scenario, seed, edits in scenarios:
        sequence = mutated(entry.sequence, edits)
        start = perf_counter()
        recover_timings = {}
        result = recover(entry, key, sequence, timings=recover_timings)
        recover_seconds = perf_counter() - start
        affected = {trace(position, len(sequence), indices)[0] for position in edits}
        coded = decode(transform(sequence, indices, inverse=True)) if affected else baseline
        restored = sum(vote(*coded[i * 3:i * 3 + 3]) == baseline[i * 3] for i in affected)
        print(json.dumps({
            "fixture": name, "fixture_sha256": sha256(data).hexdigest(),
            "scenario": scenario, "seed": seed, "substitutions": len(edits),
            "affected_bytes": len(affected), "restored_affected_percent": 100 * restored / len(affected) if affected else None,
            "status": result.status, "byte_identical": result.data == data,
            "encrypt_and_encode_seconds": round(encode_seconds, 4),
            "verify_and_decode_seconds": round(recover_seconds, 4),
            "original_bytes": len(data), "ciphertext_bytes": len(data), "triplicated_bytes": len(data) * 3,
            "phase_seconds": encode_timings | recover_timings,
            "sequence_bytes": len(sequence), "vault_growth_bytes": growth,
            "peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == "darwin" else 1024),
        }), flush=True)
        if scenario in ("clean", "single"):
            assert result.data == data
        elif scenario in ("wrong", "split"):
            assert result.data is None


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    files = parser.add_mutually_exclusive_group()
    files.add_argument("--file", type=Path)
    files.add_argument("--size", type=int, default=4096)
    parser.add_argument("--random", action="store_true")
    args = parser.parse_args()
    data = args.file.read_bytes() if args.file else (bytes(range(256)) * ((args.size + 255) // 256))[:args.size]
    if not 1 <= len(data) <= 2 * 1024 * 1024:
        parser.error("Fixture size must be between 1 byte and 2 MiB")
    evaluate(args.file.name if args.file else "synthetic.bin", data, args.random)
