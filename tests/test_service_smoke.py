import hashlib
import json
import math

import pytest
from e2e.service_smoke import AUDIO, FIX, SERVICES, check_vectors, model_api_ready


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


@pytest.mark.parametrize("code", [401, 403])
def test_auth_required(code, capsys):
    calls = []

    def request(path, timeout):
        calls.append(path)
        if path == "/v1/models":
            return code, None
        return 200, {"needs_setup": True, "initialized": False, "extra": "private"}

    with pytest.raises(PermissionError):
        model_api_ready(request, "xinference")
    assert calls == ["/v1/models", "/v1/admin/setup/status"]
    assert capsys.readouterr().out == "Blocked by required first-run account setup\n"
    calls.clear()
    with pytest.raises(PermissionError):
        model_api_ready(request, "infinity")
    assert calls == ["/v1/models"]
