"""Repeatable substitutions and authenticated reconstruction."""

from dataclasses import dataclass
from functools import lru_cache
from random import Random

from cryptography.exceptions import InvalidTag

from .engine import decode, decrypt, derive, measure, order, trace, transform, vote
from .format import BASES, SHUFFLE_LABEL


@dataclass(frozen=True)
class Recovery:
    status: str
    disagreements: int
    unresolved: int
    data: bytes | None


cached_order = lru_cache(maxsize=1)(order)


def indices_for(entry, master, *, cache=True):
    shuffle = cached_order if cache else order
    return shuffle(len(entry.sequence), derive(master, entry.salt, SHUFFLE_LABEL))


def substitutions(sequence: bytes, count: int, seed: int) -> dict[int, int]:
    if not 0 <= count <= len(sequence):
        raise ValueError("Substitution count exceeds the sequence length")
    rng = Random(seed)
    return {position: rng.choice(BASES.replace(bytes([sequence[position]]), b""))
            for position in sorted(rng.sample(range(len(sequence)), count))}


def preset(entry, indices, mode):
    pairs = {}
    for group, source in enumerate(indices):
        for offset in range(3):
            original = len(entry.sequence) - 1 - source * 3 - offset
            if original in (0, 4):
                pairs[original] = group * 3 + offset
        if len(pairs) == 2:
            break
    first, second = pairs[0], pairs[4]
    options = BASES.replace(bytes([entry.sequence[first]]), b"")
    if mode == "single":
        return {first: options[0]}
    return {first: options[0], second: options[0 if mode == "wrong" else 1]}


def mutated(sequence, edits):
    result = bytearray(sequence)
    for position, base in edits.items():
        result[position] = base
    return bytes(result)


def inspect(sequence, indices, position, coded):
    byte, copy, pair = trace(position, len(sequence), indices)
    copies = list(coded[byte * 3:byte * 3 + 3])
    return {"byte": byte, "copy": copy, "pair": pair, "copies": copies, "vote": vote(*copies)}


def vote_sequence(coded):
    ciphertext = bytearray()
    disagreements = unresolved = 0
    for i in range(0, len(coded), 3):
        a, b, c = coded[i:i + 3]
        disagreements += a != b or a != c
        winner = vote(a, b, c)
        unresolved += winner is None
        ciphertext.append(0 if winner is None else winner)
    return bytes(ciphertext), disagreements, unresolved


def recover(entry, master, sequence=None, *, timings=None):
    if sequence is None:
        sequence = entry.sequence
    if len(sequence) != entry.size * 12:
        raise ValueError("Invalid sequence size")
    indices = measure(timings, "rebuild_shuffle", indices_for, entry, master, cache=timings is None)
    original_order = measure(timings, "inverse_transform", transform, sequence, indices, inverse=True)
    coded = measure(timings, "decode", decode, original_order)
    ciphertext, disagreements, unresolved = measure(timings, "majority_vote", vote_sequence, coded)
    if unresolved:
        return Recovery("unresolved", disagreements, unresolved, None)
    try:
        data = measure(timings, "aes_verify_and_decrypt", decrypt, entry, ciphertext, master)
    except InvalidTag:
        return Recovery("authentication_failed", disagreements, 0, None)
    return Recovery("verified", disagreements, 0, data)
