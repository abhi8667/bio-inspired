# Phase 8 Demo and handoff

The README covers installation, startup, setup of the local vault and the successful and failed demo scenarios. The restart rehearsal runs the application in two separate processes with an isolated vault and the real operating-system credential backend.

**Rehearsal.** On macOS, the first process saved an encrypted entry using Keychain and exited. The second reopened the vault and recovered the singly damaged file byte for byte, rejected a wrong-majority reconstruction, and recovered the clean baseline. The rehearsal cleaned up the temporary credential. Run it with `.venv/bin/python -m scripts.rehearse`.

**Release checks.** All 11 Python tests passed, the production frontend built successfully, and browser checks covered the helix, demo keys, shuffle replay, drag rotation and recovery controls. Licensed dataset results and the chart are linked from the README.
