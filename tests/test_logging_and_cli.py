from __future__ import annotations

import io
import json
import logging
from pathlib import Path

import pytest

from dancefilter.cli import main
from dancefilter.logging_setup import configure_logging


def test_json_logs_include_extra_fields() -> None:
    stream = io.StringIO()
    configure_logging(level="DEBUG", fmt="json", stream=stream)
    logging.getLogger("dancefilter.test").info("batch done", extra={"batch_id": 3})
    record = json.loads(stream.getvalue().strip())
    assert record["msg"] == "batch done"
    assert record["level"] == "INFO"
    assert record["batch_id"] == 3
    assert record["ts"].endswith("+00:00")


def test_cli_show_config(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["show-config"]) == 0
    assert "AppConfig" in capsys.readouterr().out


def test_cli_invalid_config_returns_2(tmp_path: Path) -> None:
    bad = tmp_path / "bad.yaml"
    bad.write_text("nope: 1\n")
    assert main(["--config", str(bad), "show-config"]) == 2
