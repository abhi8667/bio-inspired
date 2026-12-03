# Kaggle Iris recovery benchmark

The [Iris Species dataset, version 2](https://www.kaggle.com/datasets/uciml/iris) is published by UCI Machine Learning on Kaggle under CC0. The benchmark uses the dataset's 5,107-byte CSV as a UTF-8 text fixture and renders the same observations into a 7,015-byte PNG and a 17,948-byte PDF. The original archive and generated fixtures are downloaded or generated locally for evaluation. The source archive SHA-256 is `1549b89782e430748d1a2db1d1ab01bd1180afb32e50e74193762b7e24b5d4f7`.

Each format runs four controlled cases and five seeds at each of three nominal substitution rates. The [raw results](iris-results.jsonl) include the actual substitution count, original fixture hash, restored-byte percentage, whole-file equality and per-stage durations. The [recovery chart](iris-recovery.png) plots two outcomes. A file must be byte-identical after authentication to count as restored. A high percentage of repaired bytes can still leave a file unrecoverable.

| Nominal rate | Byte-identical files | Mean affected bytes restored |
| --- | --- | --- |
| 0.01% | 15 / 15 | 100.00% |
| 0.1% | 11 / 15 | 99.79% |
| 1% | 0 / 15 | 96.14% |

Clean and single-copy runs recovered all three files exactly. No-majority and wrong-majority runs returned no file in all six cases.

## Reproduce

Run from the repository root with the Python environment installed.

```sh
curl -fLsS 'https://www.kaggle.com/api/v1/datasets/download/uciml/iris?datasetVersionNumber=2' -o /tmp/dna-iris-v2.zip
.venv/bin/python -m scripts.iris_fixtures /tmp/dna-iris-v2.zip /tmp/dna-iris-fixtures
for fixture in /tmp/dna-iris-fixtures/iris.txt /tmp/dna-iris-fixtures/iris.png /tmp/dna-iris-fixtures/iris.pdf; do
  .venv/bin/python -m scripts.evaluate --file "$fixture" --random
done > /tmp/dna-iris-results.jsonl
.venv/bin/python -m scripts.recovery_chart /tmp/dna-iris-results.jsonl /tmp/dna-iris-recovery.png
```

The recorded run used Python 3.14 on macOS x86-64. Seeds replay substitutions for the same stored sequence. A new encryption uses a fresh salt and nonce, so repeated benchmark runs can yield different recovery counts.
