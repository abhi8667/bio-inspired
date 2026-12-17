"""Password-protected, single-vault deployment entry point."""

from base64 import b64encode, b64decode
from binascii import Error
from hmac import compare_digest
import os
from urllib.parse import urlsplit

from fastapi import Request
from fastapi.responses import PlainTextResponse

from .app import create_app


def create_hosted_app():
    password = os.environ.get("DNA_PREVIEW_PASSWORD", "")
    if len(password) < 24:
        password = os.environ.get("DNA_PREVIEW_GENERATED_PASSWORD", "")
    if len(password) < 24:
        raise RuntimeError("Sync the Render Blueprint to generate DNA_PREVIEW_GENERATED_PASSWORD, or set DNA_PREVIEW_PASSWORD to a random password of at least 24 characters")

    try:
        vault_key = b64decode(os.environ.get("DNA_VAULT_KEY", ""), validate=True)
    except (ValueError, Error) as exc:
        raise RuntimeError("DNA_VAULT_KEY must be a base64-encoded 32-byte key") from exc
    if len(vault_key) != 32:
        raise RuntimeError("DNA_VAULT_KEY must be a base64-encoded 32-byte key")
    if not os.environ.get("DNA_VAULT"):
        raise RuntimeError("DNA_VAULT must specify the SQLite vault path")

    credential = b64encode(f"preview:{password}".encode()).decode("ascii")
    app = create_app(vault_key=vault_key)

    @app.middleware("http")
    async def require_password(request: Request, call_next):
        if request.url.path == "/healthz" and request.method in ("GET", "HEAD"):
            return PlainTextResponse("ok")

        scheme, _, supplied = request.headers.get("authorization", "").partition(" ")
        if scheme.lower() != "basic" or not compare_digest(supplied.encode(), credential.encode()):
            return PlainTextResponse("Sign in to the private preview.", 401, headers={
                "WWW-Authenticate": 'Basic realm="DNA Recovery Lab", charset="UTF-8"',
                "Cache-Control": "no-store",
            })

        if request.method not in ("GET", "HEAD", "OPTIONS"):
            origin = request.headers.get("origin")
            if request.headers.get("sec-fetch-site") == "cross-site" or (
                origin and urlsplit(origin).netloc != request.url.netloc
            ):
                return PlainTextResponse("Cross-site requests are disabled.", 403)

        response = await call_next(request)
        response.headers["Cache-Control"] = "private, no-store"
        response.headers["X-Frame-Options"] = "DENY"
        return response

    return app
