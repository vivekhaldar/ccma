# ABOUTME: Lightweight tests for ccma wrapper - parser + pure helpers only.
# ABOUTME: No subprocess mocking; API-touching behavior is covered by manual runs.

import importlib.util
import sys
from importlib.machinery import SourceFileLoader
from pathlib import Path

import pytest

_PATH = Path(__file__).parent.parent / "ccma"
_LOADER = SourceFileLoader("ccma", str(_PATH))
SPEC = importlib.util.spec_from_loader("ccma", _LOADER)
ccma = importlib.util.module_from_spec(SPEC)
sys.modules["ccma"] = ccma
_LOADER.exec_module(ccma)


def test_new_file_ids_excludes_seed():
    listing = [{"id": "a"}, {"id": "b"}, {"id": "c"}]
    assert [f["id"] for f in ccma.new_file_ids(listing, {"a", "b"})] == ["c"]


def test_new_file_ids_empty_listing():
    assert ccma.new_file_ids([], {"x"}) == []


def test_new_file_ids_skips_missing_id():
    listing = [{"id": "a"}, {}, {"id": "b"}]
    assert [f["id"] for f in ccma.new_file_ids(listing, set())] == ["a", "b"]


def test_new_file_ids_filters_non_downloadable():
    listing = [
        {"id": "input_copy", "downloadable": False},
        {"id": "agent_output", "downloadable": True},
        {"id": "no_flag_returned"},
    ]
    ids = [f["id"] for f in ccma.new_file_ids(listing, set())]
    assert ids == ["agent_output", "no_flag_returned"]


def test_parser_run_requires_all_core_flags():
    parser = ccma.build_parser()
    with pytest.raises(SystemExit):
        parser.parse_args(["run"])


def test_parser_run_parses_full_invocation():
    parser = ccma.build_parser()
    args = parser.parse_args([
        "run",
        "--agent", "ag_1",
        "--environment", "env_1",
        "--files", "a.txt", "b.txt",
        "--rubric", "rubric.md",
        "--outcome", "do the thing",
        "--output-dir", "out/",
    ])
    assert args.agent == "ag_1"
    assert args.environment == "env_1"
    assert args.files == ["a.txt", "b.txt"]
    assert args.rubric == "rubric.md"
    assert args.outcome == "do the thing"
    assert args.output_dir == "out/"
    assert args.timeout == 1800


def test_parser_agent_create_system_mutex():
    parser = ccma.build_parser()
    with pytest.raises(SystemExit):
        parser.parse_args([
            "agent-create", "--name", "a",
            "--system", "x", "--system-file", "y",
        ])
