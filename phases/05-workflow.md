# Phase 5 Application workflow

Added FastAPI upload, vault, preview, experiment, inspection, verification and download operations. The React interface connects those operations with loading states, format feedback and clear recovery results. The download route requires verification for the exact run and checks the recovered bytes again.

**Test.** `.venv/bin/python -m unittest tests.test_app -v`. Uploaded generated TXT, PDF, PNG and JPEG files, inspected substitutions and verified byte-identical downloads. Pending, wrong-majority and no-majority runs could not download. Unsupported formats were rejected.
