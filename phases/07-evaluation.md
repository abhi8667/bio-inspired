# Phase 7 Evaluation

The evaluation command exports stage timings for AES encryption, triplication and encoding, the shuffle and transform, inverse transform, decoding, majority voting, and authenticated decryption. Each run also records original size, ciphertext size, sequence bytes, growth of the SQLite vault, affected bytes restored and byte-for-byte file equality.

**Tests.** Ran 57 cases with text, PNG and PDF fixtures derived from the CC0 Kaggle Iris dataset. Clean and single-copy cases recovered all three fixtures exactly. Both targeted failure modes returned no file for each format. At 0.01%, 0.1% and 1% nominal random substitutions, 15/15, 11/15 and 0/15 runs returned byte-identical files, respectively. The [evaluation report](../evaluation/README.md) documents sources, licensing and reproduction. See the [raw results](../evaluation/iris-results.jsonl) and [recovery chart](../evaluation/iris-recovery.png).

Earlier synthetic tests covered 4 KiB, 256 KiB and 2 MiB. On the 2 MiB fixture, the transformed sequence occupied 24 MiB, and encryption through encoding and clean recovery each took about 30 seconds. The generated Iris files are smaller and suitable for the live demo.
