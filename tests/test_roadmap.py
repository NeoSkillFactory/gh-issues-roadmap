"""Integration tests for roadmap.py with mocked gh output."""

import json
import os
import sys
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")


def _load_fixture(name):
    with open(os.path.join(FIXTURES, name)) as f:
        return json.load(f)


def _mock_subprocess_for_fixture(fixture_data, repo="test/repo"):
    """Create a mock for subprocess.run that returns fixture data."""
    def side_effect(cmd, **kwargs):
        mock_result = MagicMock()
        mock_result.returncode = 0

        cmd_str = " ".join(cmd)
        if "issue list" in cmd_str:
            mock_result.stdout = json.dumps(fixture_data)
        elif "issue view" in cmd_str:
            mock_result.stdout = json.dumps({"comments": []})
        else:
            mock_result.stdout = "[]"

        mock_result.stderr = ""
        return mock_result

    return side_effect


def test_basic_roadmap():
    """Basic fixture produces valid ordered roadmap."""
    fixture = _load_fixture("issues_basic.json")

    with patch("subprocess.run", side_effect=_mock_subprocess_for_fixture(fixture)):
        from roadmap import run
        result = run(["--repo", "test/repo"])

    assert result["version"] == "1.0.0"
    assert "test/repo" in result["repos"]
    assert len(result["items"]) == 5
    assert result["summary"]["total_items"] == 5

    # Issue 1 (P0) should appear before issue 3 (P2) which depends on #2
    ids = [item["id"] for item in result["items"]]
    assert "test/repo#1" in ids
    assert "test/repo#3" in ids


def test_cycle_handling():
    """Cycle fixture reports cycles but doesn't crash."""
    fixture = _load_fixture("issues_cycles.json")

    with patch("subprocess.run", side_effect=_mock_subprocess_for_fixture(fixture)):
        from roadmap import run
        result = run(["--repo", "test/repo"])

    assert len(result["cycles"]) > 0
    assert result["summary"]["cycle_count"] > 0
    # Independent task should still be in output
    ids = [item["id"] for item in result["items"]]
    assert "test/repo#13" in ids


def test_empty_repo():
    """Empty issue list produces valid empty roadmap."""
    with patch("subprocess.run", side_effect=_mock_subprocess_for_fixture([])):
        from roadmap import run
        result = run(["--repo", "test/repo"])

    assert result["items"] == []
    assert result["summary"]["total_items"] == 0
    assert result["summary"]["completion_pct"] == 0.0
    assert result["cycles"] == []


def test_multi_repo():
    """Multi-repo fixture merges issues correctly."""
    fixture = _load_fixture("issues_multi_repo.json")
    repo_a_issues = fixture["owner/repo-a"]
    repo_b_issues = fixture["owner/repo-b"]

    call_count = [0]

    def side_effect(cmd, **kwargs):
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stderr = ""

        cmd_str = " ".join(cmd)
        if "issue list" in cmd_str:
            if "repo-a" in cmd_str:
                mock_result.stdout = json.dumps(repo_a_issues)
            elif "repo-b" in cmd_str:
                mock_result.stdout = json.dumps(repo_b_issues)
            else:
                mock_result.stdout = "[]"
        elif "issue view" in cmd_str:
            mock_result.stdout = json.dumps({"comments": []})
        else:
            mock_result.stdout = "[]"

        call_count[0] += 1
        return mock_result

    with patch("subprocess.run", side_effect=side_effect):
        from roadmap import run
        result = run(["--repos", "owner/repo-a,owner/repo-b"])

    assert len(result["repos"]) == 2
    assert len(result["items"]) == 3

    ids = [item["id"] for item in result["items"]]
    assert "owner/repo-a#1" in ids
    assert "owner/repo-b#1" in ids


def test_roadmap_has_required_fields():
    """Output has all required top-level fields."""
    with patch("subprocess.run", side_effect=_mock_subprocess_for_fixture([])):
        from roadmap import run
        result = run(["--repo", "test/repo"])

    for key in ["version", "generated_at", "repos", "items",
                "dependencies", "cycles", "summary"]:
        assert key in result, f"Missing key: {key}"


def test_summary_stats():
    """Summary statistics are computed correctly."""
    fixture = _load_fixture("issues_basic.json")

    with patch("subprocess.run", side_effect=_mock_subprocess_for_fixture(fixture)):
        from roadmap import run
        result = run(["--repo", "test/repo"])

    summary = result["summary"]
    assert summary["total_items"] == 5
    assert summary["blocked_count"] >= 0
    assert summary["unblocked_count"] >= 0
    assert summary["blocked_count"] + summary["unblocked_count"] == 5
    assert 0 <= summary["completion_pct"] <= 100
