"""Authenticated file encryption and reversible sequence transforms."""

from array import array
from dataclasses import dataclass
import hashlib
import hmac
import secrets
from time import perf_counter

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from .format import AES_LABEL, BASES, SHUFFLE_LABEL, header

COMPLEMENT = bytes.maketrans(b"ACGT", b"TGCA")
ENCODE = tuple(bytes(BASES[(byte >> shift) & 3] for shift in (6, 4, 2, 0)) for byte in range(256))
DECODE = {token: byte for byte, token in enumerate(ENCODE)}


@dataclass(frozen=True)
class Entry:
    name: str
    size: int
    salt: bytes
    nonce: bytes
    tag: bytes
    sequence: bytes


def derive(master: bytes, salt: bytes, purpose: bytes) -> bytes:
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=salt, info=purpose).derive(master)


def encode(data: bytes) -> bytes:
    return b"".join(map(ENCODE.__getitem__, data))


def decode(sequence: bytes) -> bytes:
    if len(sequence) % 4:
        raise ValueError("Invalid encoded length")
    try:
        return bytes(DECODE[sequence[i:i + 4]] for i in range(0, len(sequence), 4))
    except KeyError as exc:
        raise ValueError("Invalid encoded base") from exc


def words(key: bytes):
    counter = 0
    while True:
        digest = hmac.digest(key, counter.to_bytes(8, "big"), hashlib.sha256)
        for offset in range(0, 32, 4):
            yield int.from_bytes(digest[offset:offset + 4], "big")
        counter += 1


def order(length: int, key: bytes) -> array:
    indices = array("I", range(length // 3))
    stream = words(key)
    for i in range(len(indices) - 1, 0, -1):
        span = i + 1
        ceiling = (2**32 // span) * span
        value = next(stream)
        while value >= ceiling:
            value = next(stream)
        j = value % span
        indices[i], indices[j] = indices[j], indices[i]
    return indices


def transform(sequence: bytes, indices: array, *, inverse: bool = False) -> bytes:
    source = sequence if inverse else sequence.translate(COMPLEMENT)[::-1]
    result = bytearray(source)
    for position, original in enumerate(indices):
        start, end = (position * 3, original * 3) if inverse else (original * 3, position * 3)
        result[end:end + 3] = source[start:start + 3]
    restored = bytes(result)
    return restored[::-1].translate(COMPLEMENT) if inverse else restored


def trace(position: int, length: int, indices: array) -> tuple[int, int, int]:
    group, offset = divmod(position, 3)
    reversed_position = 3 * indices[group] + offset if group < len(indices) else position
    original = length - 1 - reversed_position
    return original // 12, (original // 4) % 3, original % 4


def measure(timings, label, operation, *args, **kwargs):
    if timings is None:
        return operation(*args, **kwargs)
    start = perf_counter()
    try:
        return operation(*args, **kwargs)
    finally:
        timings[label] = round(perf_counter() - start, 6)


def encrypt(name: str, data: bytes, master: bytes, *, timings=None) -> Entry:
    salt, nonce = secrets.token_bytes(16), secrets.token_bytes(12)
    cipher = AESGCM(derive(master, salt, AES_LABEL))
    encrypted = measure(timings, "aes_encrypt", cipher.encrypt, nonce, data, header(name, len(data), salt))
    ciphertext, tag = encrypted[:-16], encrypted[-16:]
    tripled_codes = tuple(code * 3 for code in ENCODE)
    sequence = measure(timings, "triplicate_and_encode", b"".join, map(tripled_codes.__getitem__, ciphertext))
    indices = measure(timings, "create_shuffle", order, len(sequence), derive(master, salt, SHUFFLE_LABEL))
    sequence = measure(timings, "complement_reverse_shuffle", transform, sequence, indices)
    return Entry(name, len(data), salt, nonce, tag, sequence)


def decrypt(entry: Entry, ciphertext: bytes, master: bytes) -> bytes:
    return AESGCM(derive(master, entry.salt, AES_LABEL)).decrypt(
        entry.nonce, ciphertext + entry.tag, header(entry.name, entry.size, entry.salt)
    )


def vote(first: int, second: int, third: int) -> int | None:
    if first == second or first == third:
        return first
    if second == third:
        return second
    return None
