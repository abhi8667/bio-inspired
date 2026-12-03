# DNA-inspired file encryption and recovery

Implementation plan for the [Phase 1 PRD](PRD.md). All eight milestones below belong to the first release. The demonstration succeeds when a viewer can follow a substitution on the helix through a byte vote, download an identical file after verification, and see a second run correctly refuse recovery.

## Delivery schedule

Estimates assume one developer working full time, a local single-user demo and access to licensed samples. Allow **16–23 working days**. These are planning estimates. Revisit them after measuring the shuffle and preview costs in M2.

| Milestone | Days | Depends on | Demonstrable result | PRD |
| --- | ---: | --- | --- | --- |
| M1 Project setup and format | 1–2 | — | Upload contract, sample files and helix layout | R1, R5, R6, R9 |
| M2 Reversible file engine | 3–4 | M1 | Exact in-memory round trip with position tracing | R2, R3, R4, R5, R8 |
| M3 Persistent vault | 2–3 | M2 | Close, reopen and restore a file | R1, R2, R6 |
| M4 Mutation and recovery | 2–3 | M2 | Repeatable success and failure cases | R7, R8 |
| M5 Application workflow | 2 | M3, M4 | Browser upload through verified download | R1, R6–R9 |
| M6 Interactive helix | 3–4 | M2, M5 | Trace one mutation visually | R5, R7–R9 |
| M7 Evaluation | 2–3 | M3, M4 | Reproducible measurements and regression tests | R1–R8 |
| M8 Demo and release | 1–2 | M5–M7 | Repeatable demo from a fresh install | R1–R9 |

Start sample selection in M1. Prototype the helix with a short fixture as soon as the trace format exists in M2. M3 and M4 can proceed independently. Run measurements before the final visual polish so large-file costs inform the UI.

## Proposed implementation decisions

The PRD leaves platform, key storage and capacity open. Use these defaults for the first build and validate them on the demonstration laptop.

- **Application.** Python, FastAPI, the cryptography library and SQLite. Serve a React and TypeScript interface from the same local application. Use Three.js for the helix and ordinary HTML for controls, labels and the sequence strip. Bind to loopback.
- **Keys.** Generate a random 256-bit master key on first setup and keep it in the operating system credential store. Require explicit setup for a new vault. If the key is unavailable, explain that recovery requires the original key. Never silently replace it. Decide on backup and portability before storing irreplaceable files.
- **Initial limits.** Support TXT, PDF, PNG and JPEG up to 2 MiB. Start with 48 visible base pairs and a 64-byte ciphertext preview. Make limits configurable. Measure memory and latency before increasing them.
- **Data lifetime.** Persist the baseline vault entry. Keep experimental changes separate and temporary. Release verified bytes on demand. Keep uploaded contents, raw keys and recovered bytes out of logs. Use synthetic fixtures during development.

## M1 Project setup and format

1. Create backend modules for cryptography, encoding, transforms, recovery, storage and HTTP handlers. Keep the engine callable directly from tests and evaluation scripts. Set up frontend components for the stage bar, helix, inspector and vault.
2. Define version 1 with fixed byte order, field lengths, transform order, key derivation labels and shuffle conventions. Document zero-based internal positions and one-based display positions. Reject unknown versions explicitly.
3. Define upload validation, including file size, extension and format checks. Preserve exact input bytes, including text line endings. Provide clear feedback for empty files, invalid content and over-limit uploads. Proposed empty-file policy is rejection.
4. Sketch the main screen with a central helix, stage-specific controls, a synchronized sequence strip and a persistent verification status. Design idle, loading, failed and verified states.
5. Prepare small known-answer fixtures, including repeated bytes and binary data. Start a Kaggle sample manifest with source, licence, size and permitted use.

**Exit check.** Start both development components, validate one file of each supported format and reject invalid inputs at the boundary. Review the format against a hand-worked example where byte 0x1B maps to ACGT.

## M2 Reversible file engine

1. Generate a fresh 16-byte salt for each file. Derive independent 32-byte keys with HKDF-SHA-256 and versioned purpose labels. Use AES-256-GCM with a fresh 12-byte nonce, a 16-byte tag and deterministic associated data covering the version, salt and protected header fields.
2. Repeat each ciphertext byte consecutively three times. Read bit pairs most significant first using 00 A, 01 C, 10 G and 11 T. Validate characters and expected lengths before decoding.
3. Complement A/T and C/G, reverse the sequence, then shuffle complete three-character groups. Freeze a reproducible Fisher–Yates implementation using counter-based HMAC-SHA-256 output and rejection sampling. Specify counter start, byte order and sampling rules in the format. Preserve any incomplete trailing group in the standalone transform.
4. Implement the inverse path, regenerate the order on demand, vote on each triplet and authenticate before returning bytes. Keep the nonce and tag separate from the coded payload. Treat a missing majority as a recovery failure.
5. Expose a position lookup from displayed base to original encoded index. Undo the group permutation while preserving the within-group offset, then undo reversal. Complement changes the symbol only. For original index i, the ciphertext byte is floor(i/12), the copy is floor(i/4) modulo 3 and the pair within that copy is i modulo 4.
6. Use packed buffers for sequence and index data. A 2 MiB ciphertext becomes 24 MiB of ASCII bases and over eight million groups. Benchmark the shuffle early. Regenerate or cache compact indices for an active run and return only requested windows to the browser.

**Exit check.** Round-trip all 256 byte values and representative files. Verify fixed shuffle vectors across restarts, inverse correctness for both possible tails, different orders for fixture keys and salts, and position tracing across group boundaries. Reject malformed lengths and alphabets. Measure peak memory and elapsed time on the largest fixture.

## M3 Persistent vault

1. Store a stable entry ID, format version, file metadata, original length, salt, nonce, tag and transformed sequence. Define which descriptive fields are visible in the vault. Bind immutable reconstruction fields to the authenticated header. Keep the master key and permutation outside the record.
2. Commit each entry atomically after encoding succeeds. Roll back incomplete writes. Use independent IDs for duplicate filenames and validate lengths before allocating decode buffers.
3. Implement list, open and clean restore. Paginate sequence reads. Load the original key from the credential store after restart. Handle missing keys, damaged records and unsupported versions with actionable messages.

**Exit check.** Save two files sharing a name, restart and compare each restored file byte for byte. Interrupt a save and confirm there is no partial entry. Change the header, nonce or tag independently and confirm each invalid record blocks release.

## M4 Mutation and recovery experiments

1. Accept a substitution count and integer seed. Sample distinct positions and choose a different base at each. Pin the generator version and record the entry ID, seed, settings and actual edits. A seed controls simulation only. Fresh encryption can change the underlying sequence.
2. Represent a run as edits over its immutable baseline. Reset, retry and opening another run must preserve the saved entry. Use the position lookup to implement the controlled cases below.
3. Recover solely from the experimental sequence and required metadata. Use the baseline separately for evaluation and explanatory comparisons. Count disagreements, candidate corrections, unresolved triplets and verification outcome independently.
4. Provide deterministic demo presets alongside random mode. Construct targeted substitutions through the forward position mapping so the failure demonstration works for any supported file.

| Preset | Example decoded copies | Required result |
| --- | --- | --- |
| Clean | 42, 42, 42 | Authenticate and restore |
| One damaged copy | 42, 58, 42 | Vote 42, authenticate and restore |
| No majority | 42, 58, 10 | Identify unresolved byte and stop |
| Wrong majority | 58, 58, 42 | Vote 58, fail authentication and block download |

**Exit check.** Replay each preset and a seeded random run twice. Check exact edit positions, unchanged baseline and expected results. Cover zero substitutions, out-of-range counts, several changes within one copy and damage spread across different bytes.

## M5 Application workflow

1. Expose operations to create and list entries, read stage windows, create a run, inspect a mutation, recover and download. Associate every response with the entry and run revision. Return structured errors for invalid input, missing keys, unresolved votes and failed authentication.
2. Build the complete browser flow with a simple sequence strip first. Show selected filename, sizes, stage progress, mutation controls, vote details and verification outcome. Allow retry from the saved entry.
3. Move expensive processing off the request event loop. Bound concurrent jobs and ignore late results from superseded runs. Show actual stage completion independently of animation playback.
4. Enforce verification on the server for the exact requested run. Recheck on download or use a verified result bound to that immutable run. Clear stale download controls whenever the selection or edits change. Avoid persistent plaintext exports on the server.

**Exit check.** Complete a browser round trip, switch between runs during recovery and retry after failure. Confirm a direct download request for a failed, pending or expired run returns no file bytes. Test duplicate clicks and interrupted requests.

## M6 Interactive DNA helix

1. Make the helix the main visual on a dark canvas. Render two curved backbones with connected, labeled base pairs, depth shading and restrained glow. The primary strand tracks the selected stage. Derive the complementary strand for display. Show the visible range and total length.
2. Synchronize rotation, zoom, selection, paging and jump-to-position with the accessible sequence strip. Reuse geometry and cap the number of rendered pairs independently of file size.
3. Reveal ciphertext bits, triplicated copies and encoded pairs in sequence. Animate complement, reversal and keyed group movement. For groups moving outside the visible window, show their destination and provide a jump action. Support pause, replay and stepping.
4. Compare the same demonstration sequence under two fixed test keys. Hold other inputs constant and show group identities so repeated symbols remain distinguishable. Keep the comparison separate from the saved entry.
5. Mark substitutions in amber with a symbol. Selecting one opens its before/after values, byte index, copy and vote. Distinguish a tentative repair from a verified result. Show confirmed repairs in green and failures with text and an icon.
6. Support keyboard navigation, reduced motion, narrow screens and a readable sequence view when WebGL is unavailable. Keep labels legible at normal laptop projection size.

**Exit check.** Trace first, last and off-screen mutations through the live pipeline. Check each displayed value against engine output. Repeat the successful and failed demos using only the keyboard and with motion disabled. Confirm large files retain a bounded scene.

## M7 Evaluation and regression suite

1. Select licensed Kaggle text, image and PDF fixtures spanning KB to MB. Record provenance and licence terms. Exercise the standalone codec with a compatible A/C/G/T sample from a Kaggle sequence dataset and document filtering or trimming.
2. Automate clean, targeted and seeded random runs. Start with 0%, 0.01%, 0.1% and 1% substitution rates and five fixed seeds per nonzero rate. Record rounded counts and actual rates. Include the machine, software version and fixture identity.
3. Measure encryption, encoding, shuffle, inverse shuffle, decoding, voting and decryption separately from UI playback. Report median timings, peak memory and sample counts. Record original bytes, ciphertext, triplicated bytes, sequence bytes, metadata and measured vault growth.
4. Calculate restored affected positions divided by distinct affected ciphertext positions using the known baseline. Mark the metric inapplicable when there is no damage. Count unresolved positions as unrestored. Report whole-file verification and independent byte equality separately. Include failures in the denominator for file success rates.
5. Explain overhead with an example. A 1 MiB ciphertext yields 3 MiB after triplication and 12 MiB as ASCII bases before metadata and database overhead. Report the guaranteed correction condition per byte alongside observed success by rate.

**Exit check.** Produce reproducible per-run results, timing and storage summaries, and a recovery-rate chart. Every clean and guaranteed-correctable fixture must match exactly. Both targeted failure cases must block download. Set practical limits using measured results.

## M8 Release and presentation

1. Document installation, local startup, first-run key setup, supported formats, limits, reset behavior and known recovery limits. Provide a repeatable test command and an evaluation command.
2. Rehearse the demo from a fresh install. Upload a licensed sample, inspect its ciphertext and keyed shuffle, save it, restart, reopen and apply the single-copy preset. Follow the highlighted base to the vote, verify, download and independently compare bytes.
3. Reset to the same baseline and run the wrong-majority preset. Show the incorrect vote and failed authentication. Confirm the original vault entry still restores successfully.
4. Check every R1–R9 acceptance criterion against test results or recorded demo evidence. Record unresolved defects and measured limits before release.

**Release gate.** The complete demo works after restart, all supported file types round-trip, and every failed verification blocks file release. An evaluator can reproduce the results from the documented setup.

## Optional work after acceptance

- Compare triplication with an uncoded baseline using matched fixtures, substitution rates and repeated seeds. Report absolute edits and storage costs for both.
- Evaluate Reed–Solomon as a separate versioned coding mode.
- Investigate insertion and deletion handling as a separate alignment problem.
