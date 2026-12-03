# Phase 2 Reversible encryption engine

Implemented AES-256-GCM with independent HKDF-SHA-256 purpose labels, a fresh 16-byte salt and 12-byte nonce, and a detached 16-byte tag. Ciphertext bytes become consecutive triplets before encoding as A, C, G and T. The engine complements, reverses and permutes groups of three using Fisher–Yates. Shuffle words are big-endian unsigned 32-bit slices of HMAC-SHA-256 over an eight-byte big-endian counter starting at zero. Rejection sampling avoids biased indices. Position tracing maps a displayed base to a ciphertext byte, copy and bit pair.

**Test.** `.venv/bin/python -m unittest tests.test_engine -v`. Covered all byte values, invalid symbols and lengths, a fixed shuffle vector, different fixture keys, both trailing lengths, index tracing and byte-exact authenticated round trips.
