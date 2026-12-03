# DNA Recovery Lab

A local file encryption and recovery demo with an interactive DNA double helix. The vault uses AES-256-GCM for encryption and verification. Triplication and majority voting support recovery from controlled substitutions.

## Start locally

Use Python 3.12 or later, Node 22.12 or later, pnpm 11 and an available OS credential store. Run these commands from the repository root.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
pnpm --dir web install
pnpm --dir web build
.venv/bin/python -m uvicorn dna_lab.app:app --host 127.0.0.1 --port 8765
```

Open [the local lab](http://127.0.0.1:8765). The first upload initializes the encryption key in your operating system credential store. The vault lives at `data/vault.db`. Preserve that credential to reopen the vault. The default upload limit is 2 MiB per TXT (UTF-8), PDF, PNG or JPEG file.

## Demonstration

1. Open a file and inspect the encoding, complement, reversal and keyed shuffle stages. Use **Replay shuffle** to see groups move and drag the helix to rotate it. Open the same file from the vault after restarting the server.
2. Run **One damaged copy**. Follow the marked substitution to its byte vote, select **Recover file** and download the verified result.
3. Run **Wrong majority** and recover again. The vote proceeds and authentication rejects the resulting bytes. The original vault entry can still be reopened.
4. Try the no-majority case or fixed-seed random substitutions. Use **Compare demo keys** to see the same sequence transformed under two fixture keys.

Temporary experiments expire when the server restarts or when 32 newer runs replace them. The saved entries persist.

## Tests and evaluation

```sh
.venv/bin/python -m unittest discover -v
.venv/bin/python -m scripts.rehearse
pnpm --dir web build
.venv/bin/python -m scripts.evaluate --random
.venv/bin/python -m scripts.evaluate --size 2097152
.venv/bin/python -m scripts.evaluate --file path/to/a/licensed-fixture
```

See [the implementation plan](IMPLEMENTATION_PLAN.md) [phase test records](phases/), and [Kaggle benchmark report](evaluation/README.md).
