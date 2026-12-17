"""Local browser API for the DNA recovery demonstration."""

from collections import OrderedDict
from contextlib import asynccontextmanager
from io import BytesIO
from pathlib import Path
from threading import Lock
from typing import Literal
from urllib.parse import quote
import os
import uuid

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from keyring.errors import KeyringError
from PIL import Image
from pydantic import BaseModel, Field

from .engine import COMPLEMENT, decode, encode, encrypt, order, transform
from .format import LIMIT
from .recovery import indices_for, inspect, mutated, preset, recover, substitutions
from .vault import Vault


class RunRequest(BaseModel):
    mode: Literal["clean", "single", "split", "wrong", "random"] = "single"
    count: int = Field(default=1, ge=0, le=10000)
    seed: int = Field(default=42, ge=0, le=2**32 - 1)


def validate(name, data):
    suffix = Path(name).suffix.lower()
    if not data or len(data) > LIMIT:
        raise ValueError("Choose a nonempty file up to 2 MiB")
    if suffix == ".txt":
        data.decode("utf-8")
    elif suffix == ".pdf" and data.startswith(b"%PDF-"):
        return
    elif suffix in (".png", ".jpg", ".jpeg"):
        try:
            with Image.open(BytesIO(data)) as image:
                if image.format != ("PNG" if suffix == ".png" else "JPEG"):
                    raise ValueError("Image format does not match its extension")
                image.verify()
        except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
            raise ValueError("Invalid image") from exc
    else:
        raise ValueError("Choose a valid TXT, PDF, PNG or JPEG file")


def create_app(path=None, vault_key=None):
    @asynccontextmanager
    async def lifespan(app):
        app.state.vault = Vault(path or Path(os.environ.get("DNA_VAULT", "data/vault.db")))
        yield

    app = FastAPI(lifespan=lifespan)
    runs = OrderedDict()
    verified_runs = set()
    lock = Lock()

    def key(setup=False):
        with lock:
            try:
                return vault_key if vault_key is not None else app.state.vault.key(setup=setup)
            except (LookupError, KeyringError, ValueError) as exc:
                raise HTTPException(409, "Vault key unavailable. Unlock the credential store or initialize an empty vault.") from exc

    def entry(entry_id):
        try:
            return app.state.vault.open(entry_id)
        except KeyError as exc:
            raise HTTPException(404, "Vault entry not found") from exc
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    def edits_for(entry_id, run_id):
        if run_id is None:
            return {}
        with lock:
            run = runs.get(run_id)
        if run is None or run[0] != entry_id:
            raise HTTPException(404, "Experiment expired or unavailable")
        return run[1]

    @app.post("/api/setup")
    def setup():
        key(setup=True)
        return {"ready": True}

    @app.get("/api/hosting")
    def hosting():
        return {"temporaryVault": os.environ.get("DNA_TEMPORARY_VAULT") == "true"}

    @app.get("/api/entries")
    def entries():
        return app.state.vault.list()

    @app.post("/api/entries", status_code=201)
    def upload(file: UploadFile):
        name = (file.filename or "").replace("\\", "/").rsplit("/", 1)[-1]
        try:
            data = file.file.read(LIMIT + 1)
            validate(name, data)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        stored = encrypt(name, data, key())
        return {"id": app.state.vault.save(stored), "name": name, "size": len(data), "length": len(stored.sequence)}

    @app.get("/api/entries/{entry_id}/window")
    def window(entry_id: str, start: int = 0, stage: Literal["encoded", "complement", "reverse", "stored"] = "stored", run: str | None = None):
        stored = entry(entry_id)
        sequence = stored.sequence
        length = len(sequence)
        start = min(max(0, start), max(length - 1, 0))
        edits = edits_for(entry_id, run)
        if stage != "stored":
            sequence = transform(sequence, indices_for(stored, key()), inverse=True)
            if stage in ("complement", "reverse"):
                sequence = sequence.translate(COMPLEMENT)
            if stage == "reverse":
                sequence = sequence[::-1]
        else:
            sequence = mutated(sequence, edits) if edits else sequence
        shuffle_sources = []
        if stage == "stored" and run is None:
            indices = indices_for(stored, key())
            shuffle_sources = [int(indices[i]) for i in range(start // 3, min((start + 50) // 3, len(indices)))]
        return {"start": start, "length": length, "shuffleSources": shuffle_sources, "sequence": sequence[start:start + 48].decode("ascii"),
                "changes": [i for i in edits if start <= i < start + 48] if stage == "stored" else []}

    @app.get("/api/entries/{entry_id}/preview")
    def preview(entry_id: str):
        stored = entry(entry_id)
        encoded = transform(stored.sequence, indices_for(stored, key()), inverse=True)
        return {"bits": " ".join(f"{byte:08b}" for byte in decode(encoded[:64 * 12])[::3]),
                "codedBytes": stored.size * 3}

    @app.get("/api/compare")
    def compare():
        sample = encode(b"DNA lab")
        return {"sample": sample.decode(), "first": transform(sample, order(len(sample), bytes(32))).decode(),
                "second": transform(sample, order(len(sample), bytes([1]) * 32)).decode()}

    @app.post("/api/entries/{entry_id}/runs")
    def create_run(entry_id: str, request: RunRequest):
        stored = entry(entry_id)
        try:
            if request.mode == "clean":
                edits = {}
            elif request.mode == "random":
                edits = substitutions(stored.sequence, request.count, request.seed)
            else:
                edits = preset(stored, indices_for(stored, key()), request.mode)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        run_id = uuid.uuid4().hex
        with lock:
            runs[run_id] = (entry_id, edits)
            if len(runs) > 32:
                expired, _ = runs.popitem(last=False)
                verified_runs.discard(expired)
        return {"id": run_id, "positions": sorted(edits)}

    @app.get("/api/entries/{entry_id}/runs/{run_id}/inspect/{position}")
    def inspect_run(entry_id: str, run_id: str, position: int):
        stored = entry(entry_id)
        edits = edits_for(entry_id, run_id)
        if position not in edits:
            raise HTTPException(404, "No substitution at this position")
        indices = indices_for(stored, key())
        sequence = mutated(stored.sequence, edits)
        coded = decode(transform(sequence, indices, inverse=True))
        return {"before": chr(stored.sequence[position]), "after": chr(edits[position]),
                **inspect(sequence, indices, position, coded)}

    def outcome(entry_id, run_id):
        stored = entry(entry_id)
        sequence = mutated(stored.sequence, edits_for(entry_id, run_id))
        try:
            return stored, recover(stored, key(), sequence)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post("/api/entries/{entry_id}/runs/{run_id}/recover")
    def verification(entry_id: str, run_id: str):
        _, result = outcome(entry_id, run_id)
        with lock:
            if result.data is not None and run_id in runs:
                verified_runs.add(run_id)
        return {"status": result.status, "disagreements": result.disagreements, "unresolved": result.unresolved}

    @app.get("/api/entries/{entry_id}/runs/{run_id}/download")
    def download(entry_id: str, run_id: str):
        edits_for(entry_id, run_id)
        with lock:
            if run_id not in verified_runs:
                raise HTTPException(409, "Verify the experiment before downloading")
        stored, result = outcome(entry_id, run_id)
        if result.data is None:
            raise HTTPException(409, "File could not be verified")
        return Response(result.data, media_type="application/octet-stream", headers={
            "Content-Disposition": "attachment; filename*=UTF-8''" + quote(stored.name, safe=""),
            "Cache-Control": "no-store",
        })

    dist = Path(__file__).resolve().parent.parent / "web" / "dist"
    if dist.is_dir():
        app.mount("/", StaticFiles(directory=dist, html=True), name="web")
    return app


app = create_app()
