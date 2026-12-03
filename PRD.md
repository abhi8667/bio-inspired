# DNA-Inspired File Encryption and Recovery

**Product requirements document · Phase 1 draft**

## Product objective

Build an interactive software application that encrypts a file, stores it as a transformed sequence of A, C, G and T characters, and demonstrates how redundancy can recover data after simulated corruption. The live demo concludes with a byte-for-byte comparison of the recovered file against the original.

AES-256-GCM provides confidentiality and authenticated integrity. Triplication provides limited error correction. A keyed DNA-inspired transform makes the stored sequence depend on the secret key. AES-256-GCM remains the security basis for the design.

## Users and workflow

A project demonstrator uploads a PDF, image or text file, walks an evaluator through the transformation stages, saves the result to the vault, introduces substitutions, and attempts recovery. The evaluator can see what changed, which bytes were repaired and whether the reconstructed file passed verification.

## Phase 1 requirements

| ID | Requirement | Acceptance criteria |
| --- | --- | --- |
| R1 | Accept PDF, image and text file uploads. | A valid sample of each type completes the workflow. Unsupported types and files outside the configured size limit receive a clear error. |
| R2 | Encrypt uploaded bytes with AES-256-GCM using an established cryptographic library and a unique nonce per key. | Vault recovery succeeds with the correct key. A wrong key or failed authentication blocks plaintext release. Keys and plaintext stay out of logs and visualizations. |
| R3 | Store three copies of each ciphertext byte before sequence encoding. | The coded ciphertext is three times the ciphertext size before encoding and metadata. Each byte can be restored when at least two copies match the original. |
| R4 | Encode each byte as four characters using the fixed two-bit mapping 00 → A, 01 → C, 10 → G, 11 → T. | Encoding and decoding round-trip all 256 byte values exactly. Invalid characters and invalid encoded lengths are rejected. |
| R5 | Derive a per-file transform key from the master key with HKDF-SHA-256, using a fresh stored salt and a purpose label distinct from the AES key derivation label. After encoding, apply complementary pairing, reverse the sequence and permute groups of three characters using a deterministic shuffle driven by HMAC-SHA-256 with the transform key. | The same key, salt and format version reproduce the same transform. Independent fixture keys and salts yield different permutations on a representative sequence. Inversion restores the exact sequence, including any trailing group of one or two characters. |
| R6 | Save the transformed sequence and protected reconstruction metadata in the app vault. | A saved entry can be reopened and restored using persisted parameters, including the salt, format version, nonce and authentication tag. Bind the format version and salt as AES-GCM associated data. Supply the stored nonce and tag through the AES-GCM API. Store neither the secret key nor the permutation in the vault entry. Missing or invalid metadata produces a clear failure. |
| R7 | Simulate substitutions by replacing selected characters with a different character from A, C, G or T. | A fixed seed reproduces the same changed positions and replacements for a given input and configuration. Experiments work on a copy so the saved baseline can be reused. |
| R8 | Undo the transforms, decode the sequence, vote on each byte triplet and authenticate and decrypt the result. | Show disagreements, repairs attempted and uncertainty where all three copies differ. Release the recovered file only after authentication succeeds. Show a clear failure state when reconstruction fails. |
| R9 | Visualize the pipeline from ciphertext through sequence transformation, vault storage, mutation and recovery. | A user can inspect a bounded preview of ciphertext bits and sequence stages, see substituted positions, and distinguish a repair attempt from verified reconstruction. |

## Keyed encryption workflow

1. Generate a fresh per-file salt and derive separate AES and DNA transform keys from the master key.
2. Encrypt the file with AES-256-GCM, triplicate each ciphertext byte and encode the result using the fixed A/C/G/T mapping.
3. Complement and reverse the sequence, then shuffle the complete three-character groups. Use a deterministic Fisher–Yates shuffle with unbiased index sampling from the HMAC-derived stream. Leave any trailing characters in place during the shuffle.
4. On recovery, regenerate the permutation from the key and salt, undo the transforms, decode, vote and perform AES-GCM verification before releasing the file.

The demo can apply the transform to the same sample sequence under two test keys and show the resulting group orders. The recovery demo uses the saved salt and the original key.

## DNA visualization and interaction

Use a dark interface with a central interactive double helix, compact controls beside it and a stage bar above it. Color and label the four bases consistently. Render the encoded sequence on one strand and derive the complementary strand for display. The helix shows a navigable window of the actual sequence.

- **Encrypt and encode.** As ciphertext is encoded, reveal base pairs along the helix. Label AES encryption and DNA encoding as separate stages and offer a short ciphertext preview.
- **Transform.** Animate complementary pairing, reversal and the movement of three-base groups. Let the user pause and inspect a group before and after the keyed shuffle. A demo toggle previews the same sequence under two test keys.
- **Store.** Save the sequence to the vault and let the user reopen a stored entry directly in the helix view.
- **Mutate.** Mark substitutions on the helix with an amber outline. Selecting a marker shows its sequence position and the original and substituted bases.
- **Recover.** Follow a selected mutation through the inverse transform to its byte. Show the three decoded copies and majority vote. Highlight a repaired position in green and show the authentication result separately. Enable download once verification passes.
- Provide an aligned sequence strip alongside the helix for precise inspection, with keyboard navigation and a reduced-motion mode that retains all stage information.

**Demo acceptance.** A viewer can follow one changed base from the helix to the byte-level vote and then see successful file verification. Show a second example that ends in verification failure.

## Recovery limits and verification

- One or more nucleotide substitutions affecting a single copy of a given byte can be repaired when the other two copies remain correct.
- When two or more copies at a byte position are affected, the original byte may be unrecoverable. Two identically corrupted copies can outvote the original. AES-GCM authentication must catch a wrong reconstruction before the app returns a file.
- The demo verifies successful output byte for byte against the original fixture. The vault uses AES-GCM authentication as its verification gate for recovery.

## Evaluation and demo acceptance

- Use licensed Kaggle fixtures covering PDF, image and text files from kilobytes through megabytes. Record dataset, license and file size. Use a Kaggle DNA-sequence fixture to exercise the character-to-bit mapping with compatible input.
- Run a clean round trip for each file type, a controlled recoverable mutation case and a case beyond triplication’s correction capability. Include a no-majority triplet and a wrong-majority triplet in the failure tests.
- Record encryption, decryption, encoding and decoding times, plus original, ciphertext, encoded sequence and total vault sizes. Report triplication overhead separately from sequence representation and metadata overhead.
- For each mutation run, record the seed, substitution count, number of affected ciphertext byte positions, percentage of affected positions restored, and whether the full output matched the original. Report the correction limit per byte position and the observed recovery rate under the stated mutation settings.
- Compare runs with and without error correction using the same fixtures and documented mutation rates. Label this comparison as a demo bonus. Phase 1 acceptance depends on verified round trips, correct recovery within the supported limit, and rejection of wrong reconstructions. Timing and capacity targets are pending.

## Scope and open decisions

Phase 1 covers a software-only simulation with substitution mutations and triplication. Optional extensions include a Reed–Solomon comparison and insertion or deletion experiments.

Before implementation, decide the app platform, vault persistence format, key provisioning and storage, metadata protection, and upload and preview limits. Define the versioned byte format and seed controls so experiments stay reproducible. Confirm dataset selection and licenses before distributing fixtures.

*Source: Phase 1 presentation, slides 2–18 and speaker notes. The keyed transformation is a Phase 1 design extension.*
