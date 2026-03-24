"""Tests for label_patterns module."""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from label_patterns import classify


def test_priority_colon_format():
    result = classify(["priority:high"])
    assert result["priority"] == 1
    assert result["priority_label"] == "high"


def test_priority_p_format():
    result = classify(["P0"])
    assert result["priority"] == 0
    assert result["priority_label"] == "critical"


def test_priority_p1():
    result = classify(["P1"])
    assert result["priority"] == 1


def test_priority_p2():
    result = classify(["P2"])
    assert result["priority"] == 2


def test_priority_p3():
    result = classify(["P3"])
    assert result["priority"] == 3


def test_priority_word_critical():
    result = classify(["critical"])
    assert result["priority"] == 0


def test_priority_word_minor():
    result = classify(["minor"])
    assert result["priority"] == 3


def test_priority_word_urgent():
    result = classify(["urgent"])
    assert result["priority"] == 1


def test_priority_word_major():
    result = classify(["major"])
    assert result["priority"] == 2


def test_priority_case_insensitive():
    result = classify(["PRIORITY:HIGH"])
    assert result["priority"] == 1


def test_priority_dash_separator():
    result = classify(["priority-low"])
    assert result["priority"] == 3


def test_priority_underscore_separator():
    result = classify(["priority_medium"])
    assert result["priority"] == 2


def test_milestone_detection():
    result = classify(["milestone:v2.0"])
    assert result["milestone_label"] == "v2.0"


def test_milestone_roadmap_prefix():
    result = classify(["roadmap:Q2-2026"])
    assert result["milestone_label"] == "Q2-2026"


def test_roadmap_tag_detection():
    result = classify(["roadmap:Q2", "epic:auth"])
    assert "Q2" in result["roadmap_tags"]
    assert "auth" in result["roadmap_tags"]


def test_theme_tag():
    result = classify(["theme:performance"])
    assert "performance" in result["roadmap_tags"]


def test_track_tag():
    result = classify(["track:infra"])
    assert "infra" in result["roadmap_tags"]


def test_no_matching_labels():
    result = classify(["bug", "enhancement"])
    assert result["priority"] is None
    assert result["priority_label"] is None
    assert result["milestone_label"] is None
    assert result["roadmap_tags"] == []


def test_first_priority_wins():
    result = classify(["P0", "priority:low"])
    assert result["priority"] == 0


def test_empty_labels():
    result = classify([])
    assert result["priority"] is None
    assert result["roadmap_tags"] == []


def test_mixed_labels():
    result = classify(["bug", "P1", "milestone:v3.0", "roadmap:Q4"])
    assert result["priority"] == 1
    assert result["milestone_label"] == "v3.0"
    assert "Q4" in result["roadmap_tags"]
