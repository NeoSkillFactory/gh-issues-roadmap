"""Label convention detection for GitHub issue labels.

Recognizes common priority patterns, milestone labels, and roadmap tags
without requiring user configuration.
"""

import re
import sys

# Priority patterns: (compiled_regex, priority_value)
# Order matters — first match wins
PRIORITY_PATTERNS = [
    (re.compile(r"^(?:priority[:\-_])?\s*critical\s*$", re.IGNORECASE), 0),
    (re.compile(r"^P0$", re.IGNORECASE), 0),
    (re.compile(r"^(?:priority[:\-_])?\s*high\s*$", re.IGNORECASE), 1),
    (re.compile(r"^(?:priority[:\-_])?\s*urgent\s*$", re.IGNORECASE), 1),
    (re.compile(r"^P1$", re.IGNORECASE), 1),
    (re.compile(r"^(?:priority[:\-_])?\s*medium\s*$", re.IGNORECASE), 2),
    (re.compile(r"^(?:priority[:\-_])?\s*major\s*$", re.IGNORECASE), 2),
    (re.compile(r"^P2$", re.IGNORECASE), 2),
    (re.compile(r"^(?:priority[:\-_])?\s*low\s*$", re.IGNORECASE), 3),
    (re.compile(r"^(?:priority[:\-_])?\s*minor\s*$", re.IGNORECASE), 3),
    (re.compile(r"^P3$", re.IGNORECASE), 3),
]

MILESTONE_PATTERN = re.compile(
    r"^(?:milestone|roadmap|phase)[:\-_]\s*(.+)$", re.IGNORECASE
)

ROADMAP_TAG_PATTERN = re.compile(
    r"^(?:roadmap|epic|theme|track)[:\-_]\s*(.+)$", re.IGNORECASE
)

PRIORITY_NAMES = {0: "critical", 1: "high", 2: "medium", 3: "low"}


def classify(labels):
    """Classify a list of label strings into priority, milestone, and roadmap tags.

    Args:
        labels: List of label name strings.

    Returns:
        Dict with keys: priority (int 0-3 or None), priority_label (str or None),
        milestone_label (str or None), roadmap_tags (list of str).
    """
    result = {
        "priority": None,
        "priority_label": None,
        "milestone_label": None,
        "roadmap_tags": [],
    }

    for label in labels:
        if not isinstance(label, str):
            print(f"Warning: skipping non-string label: {label!r}", file=sys.stderr)
            continue

        clean = label.strip()
        # Remove trailing emoji/special chars for matching
        clean_for_match = re.sub(r"[^\w:\-_]", "", clean)

        # Priority detection (first match wins)
        if result["priority"] is None:
            for pattern, priority_val in PRIORITY_PATTERNS:
                if pattern.match(clean_for_match):
                    result["priority"] = priority_val
                    result["priority_label"] = PRIORITY_NAMES[priority_val]
                    break

        # Milestone detection (first match wins)
        if result["milestone_label"] is None:
            m = MILESTONE_PATTERN.match(clean)
            if m:
                result["milestone_label"] = m.group(1).strip()

        # Roadmap tags (collect all)
        m = ROADMAP_TAG_PATTERN.match(clean)
        if m:
            result["roadmap_tags"].append(m.group(1).strip())

    return result
