import re
from dataclasses import dataclass
from typing import Optional, Tuple

# Represents either a single number (e.g., 5 -> (5.0, 5.0))
# or a numeric range (e.g., 1 to 95 -> (1.0, 95.0)) as (low, high).
NumericBound = Tuple[float, float]


@dataclass
class PatchNoteItem:
    category: str
    text: str
    change_type: str  # BUFF, NERF, BUGFIX, NEW, ADJUSTMENT
    diff_summary: Optional[str] = None


def _format_bound(bound: NumericBound) -> str:
    """Formats a (low, high) tuple into a compact display string."""
    low, high = bound
    # If both ends match, it came from a single number rather than a range.
    if low == high:
        return f"{low:g}"
    return f"{low:g}-{high:g}"


def _extract_last_bound(segment: str) -> Optional[NumericBound]:
    """
    Finds the final number or range ('X to Y' or 'X-Y') inside a text slice.
    Using the last match avoids grabbing earlier numbers like gem level or
    secondary stats before the actual changed value.
    """
    pattern = re.compile(
        r"([0-9]+(?:\.[0-9]+)?)"          # Group 1: required start/single number (supports decimals)
        r"(?:\s*(?:to|-)\s*"              # Optional separator: 'to' or '-' with optional spaces
        r"([0-9]+(?:\.[0-9]+)?))?",      # Group 2: optional end number for a range
        re.IGNORECASE,
    )
    matches = list(pattern.finditer(segment))
    if not matches:
        return None

    last = matches[-1]
    low = float(last.group(1))
    # If group(2) is present, we have a range; otherwise treat as a single point.
    high = float(last.group(2)) if last.group(2) is not None else low

    # Guard against inverted bounds just in case a string is written high-to-low.
    if high < low:
        low, high = high, low
    return (low, high)


def extract_numerical_diff(
    text: str,
) -> Tuple[Optional[NumericBound], Optional[NumericBound]]:
    """
    Splits a patch note around '(previously ...)' to extract:
    - old_bound: value/range inside '(previously ...)'
    - new_bound: value/range appearing before '(previously ...)'
    """
    # Capture everything inside the first '(previously ...)' parentheses.
    prev_match = re.search(r"\(previously\s+([^)]+)\)", text, re.IGNORECASE)
    if not prev_match:
        return None, None

    old_bound = _extract_last_bound(prev_match.group(1))

    # Look only at text before '(previously' so we match the updated value.
    before_prev = text[: prev_match.start()]
    new_bound = _extract_last_bound(before_prev)
    return old_bound, new_bound


def _bound_midpoint(bound: NumericBound) -> float:
    """Computes the average of a bound so single numbers and ranges compare cleanly."""
    return (bound[0] + bound[1]) / 2.0


def classify_note(category: str, text: str) -> PatchNoteItem:
    """Classifies a single patch note line into a structured PatchNoteItem."""
    clean_text = text.strip()
    lower_text = clean_text.lower()

    # Attempt to extract old vs. new numeric bounds up front for display and scoring.
    old_bound, new_bound = extract_numerical_diff(clean_text)
    diff_str = (
        f"{_format_bound(old_bound)} -> {_format_bound(new_bound)}"
        if (old_bound is not None and new_bound is not None)
        else None
    )

    # 1. Bugfixes: checked early so stat words inside bug descriptions
    # (like "damage was reduced") do not get misclassified as balance changes.
    if lower_text.startswith("fixed a bug") or lower_text.startswith("fixed an issue"):
        return PatchNoteItem(category, clean_text, "BUGFIX", diff_str)

    # 2. New additions: catch newly added mechanics or keystones.
    if lower_text.startswith("added ") or "new keystone" in lower_text:
        return PatchNoteItem(category, clean_text, "NEW", diff_str)

    # 3. Numerical comparisons: compare midpoints when both bounds exist.
    if old_bound is not None and new_bound is not None:
        old_mid = _bound_midpoint(old_bound)
        new_mid = _bound_midpoint(new_bound)

        # Costs, cooldowns, reservations, and delays behave inversely:
        # smaller numbers generally help the player (BUFF), larger ones hurt (NERF).
        is_cost_or_cd = any(
            k in lower_text for k in ["cooldown", "cost", "reservation", "delay"]
        )
        if new_mid > old_mid:
            change = "NERF" if is_cost_or_cd else "BUFF"
        elif new_mid < old_mid:
            change = "BUFF" if is_cost_or_cd else "NERF"
        else:
            change = "ADJUSTMENT"
        return PatchNoteItem(category, clean_text, change, diff_str)

    # 4. Keyword fallbacks: used when there is no '(previously ...)' comparison.
    if any(w in lower_text for w in ["no longer disables", "no longer prevents", "increased"]):
        return PatchNoteItem(category, clean_text, "BUFF", diff_str)
    if any(w in lower_text for w in ["removed", "no longer allows", "reduced"]):
        return PatchNoteItem(category, clean_text, "NERF", diff_str)

    # 5. Default fallback when no strong signal matches.
    return PatchNoteItem(category, clean_text, "ADJUSTMENT", diff_str)