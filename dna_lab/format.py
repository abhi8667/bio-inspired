"""Parameters for the first vault format."""

import json

VERSION = 1
LIMIT = 2 * 1024 * 1024
BASES = b"ACGT"
AES_LABEL = b"dna-lab/v1/aes"
SHUFFLE_LABEL = b"dna-lab/v1/shuffle"


def header(name: str, size: int, salt: bytes) -> bytes:
    return json.dumps(
        [VERSION, name, size, salt.hex()], ensure_ascii=True, separators=(",", ":")
    ).encode("ascii")
