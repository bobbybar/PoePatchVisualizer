##Initial version of the patch note classifier. This is a simple rule-based classifier that uses regex and keyword matching to classify patch notes into categories like BUFF, NERF, BUGFIX, NEW, and ADJUSTMENT.

import re
from dataclasses import dataclass
from typing import Optional, Tuple

@dataclass
class PatchNoteItem:
    category: str
    text: str
    change_type: str  # BUFF, NERF, BUGFIX, NEW, ADJUSTMENT
    diff_summary: Optional[str] = None

def extract_numerical_diff(text: str) -> Tuple[Optional[float], Optional[float]]:
    """
    Finds patterns like 'now grants 35% ... (previously 30%)'
    Returns (old_val, new_val) if comparable numbers exist.
    """
    prev_match = re.search(r'\(previously\s+([0-9]+(?:\.[0-9]+)?)', text, re.IGNORECASE)
    if not prev_match:
        return None, None
    
    old_val = float(prev_match.group(1))
    # Look for the number immediately preceding the '(previously' clause
    before_prev = text[:prev_match.start()]
    new_matches = re.findall(r'([0-9]+(?:\.[0-9]+)?)', before_prev)
    
    if new_matches:
        new_val = float(new_matches[-1])
        return old_val, new_val
    return old_val, None

def classify_note(category: str, text: str) -> PatchNoteItem:
    """Classifies a single patch note bullet into a structured object."""
    clean_text = text.strip()
    lower_text = clean_text.lower()
    
    old_val, new_val = extract_numerical_diff(clean_text)
    diff_str = f"{old_val:g} -> {new_val:g}" if (old_val is not None and new_val is not None) else None

    # 1. Bugfixes
    if lower_text.startswith("fixed a bug") or lower_text.startswith("fixed an issue"):
        return PatchNoteItem(category, clean_text, "BUGFIX", diff_str)
    
    # 2. New Additions
    if lower_text.startswith("added ") or "new keystone" in lower_text:
        return PatchNoteItem(category, clean_text, "NEW", diff_str)

    # 3. Numerical Buffs vs Nerfs
    if old_val is not None and new_val is not None:
        # Handle cooldown/cost reductions as buffs if keywords are present
        is_cost_or_cd = any(k in lower_text for k in ["cooldown", "cost", "reservation", "delay"])
        if new_val > old_val:
            change = "NERF" if is_cost_or_cd else "BUFF"
        elif new_val < old_val:
            change = "BUFF" if is_cost_or_cd else "NERF"
        else:
            change = "ADJUSTMENT"
        return PatchNoteItem(category, clean_text, change, diff_str)

    # 4. Keyword fallbacks
    if any(w in lower_text for w in ["no longer disables", "no longer prevents", "increased"]):
        return PatchNoteItem(category, clean_text, "BUFF", diff_str)
    if any(w in lower_text for w in ["removed", "no longer allows", "reduced"]):
        return PatchNoteItem(category, clean_text, "NERF", diff_str)

    return PatchNoteItem(category, clean_text, "ADJUSTMENT", diff_str)