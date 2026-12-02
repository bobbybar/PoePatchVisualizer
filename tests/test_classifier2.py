from src.classifier import classify_note, extract_numerical_diff


def test_range_extraction_and_buff_classification() -> None:
    line = "Lightning Strike now deals 1 to 95 lightning damage (previously 1 to 70)."
    old_bound, new_bound = extract_numerical_diff(line)
    assert old_bound == (1.0, 70.0)
    assert new_bound == (1.0, 95.0)

    item = classify_note("Skill Gems", line)
    assert item.change_type == "BUFF"
    assert item.diff_summary == "1-70 -> 1-95"


def test_hyphenated_range_nerf_classification() -> None:
    line = "Added damage range is now 4-8 physical damage (previously 10-18)."
    item = classify_note("Items", line)
    assert item.change_type == "NERF"
    assert item.diff_summary == "10-18 -> 4-8"


def test_scalar_cooldown_buff_and_bugfix_priority() -> None:
    cd_item = classify_note(
        "Skill Gems",
        "Arc now has a base cooldown of 4.0 seconds (previously 6.0 seconds).",
    )
    assert cd_item.change_type == "BUFF"
    assert cd_item.diff_summary == "6 -> 4"

    bug_item = classify_note(
        "Bug Fixes",
        "Fixed a bug where a monster's damage was reduced when entering a new arena.",
    )
    assert bug_item.change_type == "BUGFIX"


if __name__ == "__main__":
    test_range_extraction_and_buff_classification()
    test_hyphenated_range_nerf_classification()
    test_scalar_cooldown_buff_and_bugfix_classification()
    print("All classifier assertions passed.")