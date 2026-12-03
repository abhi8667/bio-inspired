# Phase 3 Persistent vault

Added SQLite storage, atomic inserts, distinct identifiers for duplicate names, format and metadata validation on load, and operating-system credential storage. New keys are initialized only for an empty vault. Saved entries persist while experiment runs remain in memory.

**Test.** `.venv/bin/python -m unittest tests.test_recovery.VaultTests -v`. Reopened two duplicate-name entries with their original bytes and verified that an existing vault with a missing credential refuses to generate a replacement. The automated test injects a fixture key and mocks credential lookup.
