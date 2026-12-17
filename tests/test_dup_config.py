"""D27: a results/dup_config_*.json threshold wins over the one tuned on generated validation."""
import json

import kural.eval as ev
import kural.pipeline as pl


def _write(path, mode, thr):
    path.write_text(json.dumps({"dup_mode": mode, "dup_threshold": thr}), encoding="utf-8")


def test_dup_config_file_wins(tmp_path, monkeypatch):
    monkeypatch.setattr(pl, "RESULTS_DIR", tmp_path)
    monkeypatch.setattr(ev, "RESULTS_DIR", tmp_path)
    _write(tmp_path / "e5_val_20261217-1427.json", "same_ward_centered_dept", 0.41)
    assert pl.dup_config_from_results() == ("same_ward_centered_dept", 0.41)
    assert ev.latest_dup_config()["dup_threshold"] == 0.41
    _write(tmp_path / "dup_config_aidev_20261217-2010.json", "same_ward_centered_dept", 0.30)
    assert pl.dup_config_from_results() == ("same_ward_centered_dept", 0.30)
    assert ev.latest_dup_config()["file"] == "dup_config_aidev_20261217-2010.json"
