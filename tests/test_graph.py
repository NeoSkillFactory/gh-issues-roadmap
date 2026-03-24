"""Tests for graph module."""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from graph import build_graph, topological_sort


def _make_issue(number, body="", priority=None, repo="test/repo", comments=None):
    return {
        "number": number,
        "body": body,
        "labels": [],
        "comments": comments or [],
        "_repo": repo,
        "priority": priority,
    }


def test_linear_chain():
    """A depends on B depends on C => order is C, B, A."""
    issues = [
        _make_issue(1, "depends on #2", priority=1),
        _make_issue(2, "depends on #3", priority=1),
        _make_issue(3, "", priority=1),
    ]
    edges, known, pmap = build_graph(issues)
    sorted_ids, dep_edges, cycles = topological_sort(edges, known, pmap)

    assert cycles == []
    idx1 = sorted_ids.index("test/repo#1")
    idx2 = sorted_ids.index("test/repo#2")
    idx3 = sorted_ids.index("test/repo#3")
    assert idx3 < idx2 < idx1


def test_diamond_dependency():
    """D is needed by both B and C, which are needed by A."""
    issues = [
        _make_issue(1, "depends on #2\ndepends on #3", priority=1),
        _make_issue(2, "depends on #4", priority=1),
        _make_issue(3, "depends on #4", priority=1),
        _make_issue(4, "", priority=0),
    ]
    edges, known, pmap = build_graph(issues)
    sorted_ids, dep_edges, cycles = topological_sort(edges, known, pmap)

    assert cycles == []
    idx1 = sorted_ids.index("test/repo#1")
    idx4 = sorted_ids.index("test/repo#4")
    assert idx4 < idx1


def test_priority_tiebreak():
    """Unrelated issues sorted by priority."""
    issues = [
        _make_issue(1, "", priority=2),
        _make_issue(2, "", priority=0),
        _make_issue(3, "", priority=1),
    ]
    edges, known, pmap = build_graph(issues)
    sorted_ids, dep_edges, cycles = topological_sort(edges, known, pmap)

    assert cycles == []
    idx1 = sorted_ids.index("test/repo#1")
    idx2 = sorted_ids.index("test/repo#2")
    idx3 = sorted_ids.index("test/repo#3")
    assert idx2 < idx3 < idx1


def test_cycle_detection():
    """A->B->C->A cycle detected."""
    issues = [
        _make_issue(1, "depends on #3", priority=1),
        _make_issue(2, "depends on #1", priority=1),
        _make_issue(3, "depends on #2", priority=1),
    ]
    edges, known, pmap = build_graph(issues)
    sorted_ids, dep_edges, cycles = topological_sort(edges, known, pmap)

    assert len(cycles) > 0
    cycle_nodes = set()
    for c in cycles:
        cycle_nodes.update(c)
    assert "test/repo#1" in cycle_nodes
    assert "test/repo#2" in cycle_nodes
    assert "test/repo#3" in cycle_nodes


def test_self_reference_ignored():
    """Self-reference produces no edge."""
    issues = [
        _make_issue(5, "blocked by #5", priority=1),
    ]
    edges, known, pmap = build_graph(issues)
    assert len(edges) == 0


def test_external_reference():
    """Reference to issue not in set marked as external."""
    issues = [
        _make_issue(1, "depends on #999", priority=1),
    ]
    edges, known, pmap = build_graph(issues)
    sorted_ids, dep_edges, cycles = topological_sort(edges, known, pmap)

    ext_edges = [e for e in dep_edges if e["external"]]
    assert len(ext_edges) == 1
    assert ext_edges[0]["to"] == "test/repo#999"


def test_cross_repo_reference():
    """Cross-repo blocked by creates correct edge."""
    issues = [
        _make_issue(1, "blocked by other/repo#10", priority=1, repo="test/repo"),
    ]
    edges, known, pmap = build_graph(issues)
    assert any(
        e == ("test/repo#1", "other/repo#10") for e in edges
    )


def test_blocks_reverse_direction():
    """'blocks #5' in issue #3 => edge from #5 to #3."""
    issues = [
        _make_issue(3, "blocks #5", priority=1),
        _make_issue(5, "", priority=2),
    ]
    edges, known, pmap = build_graph(issues)
    # #5 depends on #3
    assert ("test/repo#5", "test/repo#3") in edges


def test_empty_graph():
    """No issues => empty result."""
    edges, known, pmap = build_graph([])
    sorted_ids, dep_edges, cycles = topological_sort(edges, known, pmap)
    assert sorted_ids == []
    assert dep_edges == []
    assert cycles == []


def test_no_dependencies():
    """Issues without deps sorted by priority."""
    issues = [
        _make_issue(1, "", priority=3),
        _make_issue(2, "", priority=0),
        _make_issue(3, "", priority=1),
    ]
    edges, known, pmap = build_graph(issues)
    sorted_ids, dep_edges, cycles = topological_sort(edges, known, pmap)

    assert dep_edges == []
    assert cycles == []
    assert len(sorted_ids) == 3
    # P0 first
    assert sorted_ids[0] == "test/repo#2"


def test_comment_dependency():
    """Dependencies in comments are detected."""
    issues = [
        _make_issue(1, "", priority=1,
                    comments=[{"body": "blocked by #2"}]),
        _make_issue(2, "", priority=0),
    ]
    edges, known, pmap = build_graph(issues)
    assert ("test/repo#1", "test/repo#2") in edges
