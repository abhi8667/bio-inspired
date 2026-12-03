"""Exercise the real OS credential store across two independent app processes."""

from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient
import keyring

from dna_lab.app import create_app

FIXTURE = b"DNA Recovery Lab restart rehearsal\n"


def rehearse(path, stage):
    with TestClient(create_app(path)) as client:
        if stage == "save":
            client.post("/api/setup").raise_for_status()
            uploaded = client.post("/api/entries", files={"file": ("rehearsal.txt", FIXTURE)})
            uploaded.raise_for_status()
            print("Saved an encrypted entry using the OS credential store")
            return
        records = client.get("/api/entries").raise_for_status().json()
        assert len(records) == 1
        base = "/api/entries/" + records[0]["id"]
        for mode, expected in (("single", "verified"), ("wrong", "authentication_failed"), ("clean", "verified")):
            run = client.post(base + "/runs", json={"mode": mode}).raise_for_status().json()
            url = base + "/runs/" + run["id"]
            status = client.post(url + "/recover").raise_for_status().json()["status"]
            assert status == expected
            download = client.get(url + "/download")
            if expected == "verified":
                assert download.status_code == 200 and download.content == FIXTURE
            else:
                assert download.status_code == 409
            print(f"{mode}: {status}")


def main():
    with TemporaryDirectory(prefix="dna-lab-rehearsal-") as temp:
        path = Path(temp, "vault.db").resolve()
        try:
            for stage in ("save", "restore"):
                subprocess.run([sys.executable, "-m", "scripts.rehearse", str(path), stage], check=True)
        finally:
            service = "DNA Recovery Lab"
            if keyring.get_password(service, str(path)) is not None:
                keyring.delete_password(service, str(path))


if __name__ == "__main__":
    if len(sys.argv) == 3:
        rehearse(Path(sys.argv[1]), sys.argv[2])
    else:
        main()
