# Phase 4 Mutation and recovery

Added repeatable seeded substitutions and clean, single-copy, wrong-majority and no-majority scenarios. Substitutions operate on an experimental copy. The engine counts disagreements and unresolved triplets. Recovery checks AES-GCM before returning bytes.

**Test.** `.venv/bin/python -m unittest tests.test_recovery.RecoveryTests -v`. Successful recovery returned identical bytes. Wrong-majority and no-majority cases withheld bytes. Covered repeatability, count validation, intact baselines, wrong keys and tampered authentication inputs.
