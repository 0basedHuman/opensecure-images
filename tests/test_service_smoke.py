import hashlib
import json
import math

import pytest
from e2e.service_smoke import AUDIO, FIX, SERVICES, check_vectors


def test_local_fixtures():
    pins = json.loads((FIX / "models.json").read_text())
    assert set(pins) == {m for _, _, models in SERVICES.values() for m in models}
    assert hashlib.sha256((FIX / "speech.wav").read_bytes()).hexdigest() == AUDIO
    for model, record in pins.items():
        assert record["license"] in {"apache-2.0", "mit"}
        assert len(record["revision"]) == 40
        assert (
            "model.bin" if model.startswith("Systran/") else "model.safetensors"
        ) in record["files"]
        for size, sha in record["files"].values():
            assert 0 < size < 160000000 and len(sha) == 64


def test_vector_gate():
    first = [1.0] * 384

    def validate(second):
        check_vectors({"data": [{"embedding": first}, {"embedding": second}]})

    validate([2.0] * 384)
    for bad in (first, [1.0], [0.0] * 384, [math.nan] * 384, [True] * 384):
        with pytest.raises(ValueError):
            validate(bad)
