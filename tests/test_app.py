from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from fastapi.testclient import TestClient
from PIL import Image

from dna_lab.app import create_app


class AppTests(unittest.TestCase):
    def test_shuffle_window_tracks_triplet_origins(self):
        with TemporaryDirectory() as directory, TestClient(create_app(Path(directory) / "db", bytes(32))) as client:
            entry = client.post("/api/entries", files={"file": ("test.txt", b"test data")}).json()
            url = f"/api/entries/{entry['id']}/window"
            stored = client.get(url, params={"start": 5}).json()
            self.assertEqual(stored["start"], 5)
            self.assertEqual(len(stored["sequence"]), 48)
            for i, base in enumerate(stored["sequence"]):
                group, offset = divmod(stored["start"] + i, 3)
                original = stored["shuffleSources"][group - stored["start"] // 3] * 3 + offset
                expected = client.get(url, params={"stage": "reverse", "start": original}).json()
                self.assertEqual(expected["sequence"][0], base)

    def test_file_workflow(self):
        png, jpeg, pdf = BytesIO(), BytesIO(), BytesIO()
        image = Image.new("RGB", (2, 2))
        for stream, file_format in ((png, "PNG"), (jpeg, "JPEG"), (pdf, "PDF")):
            image.save(stream, format=file_format)
        with TemporaryDirectory() as directory, TestClient(create_app(Path(directory) / "db", bytes(32))) as client:
            for name, data in (("demo.txt", b"test"), ("demo.pdf", pdf.getvalue()),
                               ("demo.png", png.getvalue()), ("demo.jpeg", jpeg.getvalue())):
                response = client.post("/api/entries", files={"file": (name, data)})
                self.assertEqual(response.status_code, 201, response.text)
                base = "/api/entries/" + response.json()["id"]
                for mode, expected in (("single", "verified"), ("wrong", "authentication_failed"), ("split", "unresolved")):
                    run = client.post(base + "/runs", json={"mode": mode}).json()
                    run_url = base + "/runs/" + run["id"]
                    position = run["positions"][0]
                    self.assertNotEqual(client.get(f"{run_url}/inspect/{position}").json()["before"],
                                        client.get(f"{run_url}/inspect/{position}").json()["after"])
                    self.assertEqual(client.get(run_url + "/download").status_code, 409)
                    self.assertEqual(client.post(run_url + "/recover").json()["status"], expected)
                    restored = client.get(run_url + "/download")
                    if mode == "single":
                        self.assertEqual(restored.content, data)
                    else:
                        self.assertEqual(restored.status_code, 409)
            self.assertEqual(client.post("/api/entries", files={"file": ("bad.exe", b"x")}).status_code, 422)
