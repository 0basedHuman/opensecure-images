import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from tools.transport import rehearse, verify


class Copy(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.store = self.root / "out"

    def image(self, value):
        src = self.root / value
        blobs = src / "blobs/sha256"
        blobs.mkdir(parents=True)

        def save(obj):
            data = json.dumps(obj).encode()
            key = hashlib.sha256(data).hexdigest()
            (blobs / key).write_bytes(data)
            return {"size": len(data), "digest": "sha256:" + key}

        manifest = save(
            {
                "schemaVersion": 2,
                "config": save({"os": "linux", "architecture": "amd64"}),
                "layers": [save(value)],
            }
        )
        (src / "index.json").write_text(
            json.dumps({"schemaVersion": 2, "manifests": [manifest]})
        )
        (src / "oci-layout").write_text('{"imageLayoutVersion":"1.0.0"}')
        return src, manifest["digest"]

    def test_integrity(self):
        src, digest = self.image("a")
        with self.assertRaises(ValueError):
            verify(src, digest, "arm64")
        with self.assertRaises(ValueError):
            verify(src, "sha256:" + "0" * 64, "amd64")
        verify(src, digest, "amd64")[-1].write_bytes(b"bad")
        with self.assertRaises(ValueError):
            verify(src, digest, "amd64")

    def test_descriptor_disagrees(self):
        src, digest = self.image("d")
        path = src / "index.json"
        index = json.loads(path.read_text())
        index["manifests"][0]["platform"] = {"architecture": "arm64", "os": "linux"}
        path.write_text(json.dumps(index))
        with self.assertRaises(ValueError):
            verify(src, digest, "amd64")

    def test_recovery(self):
        first, second = self.image("a"), self.image("b")

        def move(pair, tag, n, prev=None, valid=True):
            return rehearse(
                pair[0], self.store, tag, pair[1], "amd64", prev, n, lambda *_: valid
            )

        move(first, "one", 1)
        journal = self.store / "journal.json"
        prior = json.loads(journal.read_text())[0]
        self.assertEqual(move(first, "one", 1), "unchanged")
        with self.assertRaises(ValueError):
            move(second, "one", 2, prior)
        with self.assertRaises(ValueError):
            move(second, "two", 2, prior, False)
        self.assertEqual(json.loads(journal.read_text()), [prior])
        move(second, "two", 2, prior)
        with self.assertRaises(ValueError):
            move(first, "one", 3, prior)
        move(first, "one", 3, json.loads(journal.read_text())[-1])
        self.assertEqual(json.loads(journal.read_text())[-1]["digest"], first[1])
