import pytest

from tools.baseline import fresh_directory


def test_no_in_place_reuse(tmp_path):
    fresh_directory(tmp_path)
    with pytest.raises(FileExistsError):
        fresh_directory(tmp_path)


def test_orphan_report(tmp_path):
    (tmp_path/"grype.json").write_text("{}")
    with pytest.raises(FileExistsError):
        fresh_directory(tmp_path)
