"""Dependency graph construction, topological sort, and cycle detection.

Builds a directed graph from GitHub issue cross-references and produces
a dependency-respecting ordering using Kahn's algorithm.
"""

import re
from collections import defaultdict

# Patterns for "this issue depends on X"
DEPENDS_ON_RE = re.compile(
    r"(?:blocked\s+by|depends\s+on|after|requires|waiting\s+on)"
    r"\s+(?:([\w\-]+/[\w\-]+))?#(\d+)",
    re.IGNORECASE,
)

# Patterns for "this issue blocks X" (reverse direction)
BLOCKS_RE = re.compile(
    r"(?:blocks|unblocks|required\s+by)"
    r"\s+(?:([\w\-]+/[\w\-]+))?#(\d+)",
    re.IGNORECASE,
)


def _make_id(repo, number):
    """Create a canonical issue identifier."""
    return f"{repo}#{number}"


def _extract_edges(issue):
    """Extract dependency edges from an issue's body and comments.

    Returns list of (from_id, to_id) tuples where from_id depends on to_id.
    """
    edges = []
    repo = issue.get("_repo", "unknown/unknown")
    issue_id = _make_id(repo, issue["number"])

    texts = [issue.get("body") or ""]
    for comment in issue.get("comments", []):
        texts.append(comment.get("body") or "")

    full_text = "\n".join(texts)

    # "blocked by #N" => this issue depends on #N
    for match in DEPENDS_ON_RE.finditer(full_text):
        ref_repo = match.group(1) or repo
        ref_num = int(match.group(2))
        dep_id = _make_id(ref_repo, ref_num)
        if dep_id != issue_id:  # skip self-references
            edges.append((issue_id, dep_id))

    # "blocks #N" => #N depends on this issue
    for match in BLOCKS_RE.finditer(full_text):
        ref_repo = match.group(1) or repo
        ref_num = int(match.group(2))
        dep_id = _make_id(ref_repo, ref_num)
        if dep_id != issue_id:  # skip self-references
            edges.append((dep_id, issue_id))

    return edges


def build_graph(issues):
    """Build dependency graph from classified issues.

    Args:
        issues: List of issue dicts with _repo, number, body, comments.

    Returns:
        Tuple of (edges, known_ids, priority_map) where:
        - edges: list of (from_id, to_id) dependency tuples
        - known_ids: set of all issue IDs in the input
        - priority_map: dict mapping issue ID to priority (int or 999)
    """
    all_edges = []
    known_ids = set()
    priority_map = {}

    for issue in issues:
        repo = issue.get("_repo", "unknown/unknown")
        issue_id = _make_id(repo, issue["number"])
        known_ids.add(issue_id)
        pri = issue.get("priority")
        priority_map[issue_id] = pri if pri is not None else 999
        all_edges.extend(_extract_edges(issue))

    return all_edges, known_ids, priority_map


def topological_sort(edges, known_ids, priority_map):
    """Perform topological sort with cycle detection.

    Uses Kahn's algorithm with priority-based tiebreaking.
    Cycles are detected via Tarjan's SCC algorithm on remaining nodes.

    Args:
        edges: list of (from_id, to_id) tuples
        known_ids: set of known issue IDs
        priority_map: dict of issue_id -> priority int

    Returns:
        Tuple of (sorted_ids, dep_edges, cycles) where:
        - sorted_ids: list of issue IDs in dependency order
        - dep_edges: list of edge dicts with from, to, external
        - cycles: list of lists of issue IDs forming cycles
    """
    # Build adjacency list: adj[A] = [B] means A depends on B
    # For Kahn's: we need "A must come after B", so B -> A in processing
    adj = defaultdict(set)      # node -> set of nodes that depend on it
    in_degree = defaultdict(int)
    all_nodes = set(known_ids)

    dep_edges = []
    for from_id, to_id in edges:
        is_external = to_id not in known_ids
        dep_edges.append({
            "from": from_id,
            "to": to_id,
            "external": is_external,
        })
        all_nodes.add(from_id)
        all_nodes.add(to_id)
        # from_id depends on to_id => to_id must come first
        adj[to_id].add(from_id)
        in_degree[from_id] = in_degree.get(from_id, 0) + 1

    # Ensure all nodes have an in_degree entry
    for node in all_nodes:
        if node not in in_degree:
            in_degree[node] = 0

    # Kahn's algorithm with priority tiebreak
    queue = []
    for node in all_nodes:
        if in_degree[node] == 0:
            queue.append(node)
    queue.sort(key=lambda n: priority_map.get(n, 999))

    sorted_ids = []
    while queue:
        node = queue.pop(0)
        sorted_ids.append(node)
        for dependent in sorted(adj[node], key=lambda n: priority_map.get(n, 999)):
            in_degree[dependent] -= 1
            if in_degree[dependent] == 0:
                queue.append(dependent)
        queue.sort(key=lambda n: priority_map.get(n, 999))

    # Cycle detection on remaining nodes
    remaining = all_nodes - set(sorted_ids)
    cycles = _find_sccs(remaining, edges) if remaining else []

    # Append cyclic nodes at the end
    for node in sorted(remaining, key=lambda n: priority_map.get(n, 999)):
        if node not in sorted_ids:
            sorted_ids.append(node)

    return sorted_ids, dep_edges, cycles


def _find_sccs(nodes, edges):
    """Find strongly connected components among remaining nodes.

    Uses Kosaraju's algorithm (two-pass DFS) which is simpler to implement
    iteratively than Tarjan's.
    """
    node_set = set(nodes)
    adj = defaultdict(list)
    rev = defaultdict(list)
    for from_id, to_id in edges:
        if from_id in node_set and to_id in node_set:
            adj[from_id].append(to_id)
            rev[to_id].append(from_id)

    # Pass 1: compute finish order via iterative DFS
    visited = set()
    finish_order = []
    for start in node_set:
        if start in visited:
            continue
        dfs_stack = [(start, False)]
        while dfs_stack:
            node, processed = dfs_stack.pop()
            if processed:
                finish_order.append(node)
                continue
            if node in visited:
                continue
            visited.add(node)
            dfs_stack.append((node, True))
            for neighbor in adj.get(node, []):
                if neighbor not in visited:
                    dfs_stack.append((neighbor, False))

    # Pass 2: DFS on reversed graph in reverse finish order
    visited2 = set()
    sccs = []
    for start in reversed(finish_order):
        if start in visited2:
            continue
        scc = []
        dfs_stack = [start]
        while dfs_stack:
            node = dfs_stack.pop()
            if node in visited2:
                continue
            visited2.add(node)
            scc.append(node)
            for neighbor in rev.get(node, []):
                if neighbor not in visited2:
                    dfs_stack.append(neighbor)
        sccs.append(scc)

    # Only return SCCs with more than one node (actual cycles)
    return [scc for scc in sccs if len(scc) > 1]
