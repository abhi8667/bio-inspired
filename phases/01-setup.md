# Phase 1 Project setup and format

Created the Python package, frontend build configuration, runtime exclusions and version 1 format constants. The authenticated header is compact ASCII JSON with version, filename, plaintext length and salt hex in that order. Internal sequence positions are zero-based. The browser uses one-based positions.

Verified with `python3 -m unittest tests.test_format`. Both format tests passed. Upload validation is exercised with the HTTP integration in Phase 5.
