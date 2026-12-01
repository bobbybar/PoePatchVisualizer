from src.classifier import classify_note

SAMPLE_NOTES = [
    # Straightforward buffs & nerfs
    ("Skill Gems", "Fireball now deals 20% more damage at gem level 20 (previously 15% more damage)."),
    ("Skill Gems", "Arc now has a base cooldown of 4.0 seconds (previously 6.0 seconds)."),
    ("Skill Gems", "Righteous Fire now reserves 35% of maximum Life (previously 25%)."),
    ("Skill Gems", " Tornado Shot now fires 2 additional projectiles (previously 4)."),

    # Bugfixes with balance-like wording
    ("Bug Fixes", "Fixed a bug where a monster's damage was reduced when entering a new arena."),
    ("Bug Fixes", "Fixed a bug where cooldown recovery rate was increased twice by the same passive."),

    # New additions
    ("Passive Tree", "Added a new Keystone passive skill: Void Conduit."),

    # Edge cases likely to trip up basic rules
    ("Skill Gems", "Lightning Strike now deals 1 to 95 lightning damage (previously 1 to 70)."),
    ("Monsters", "Abyssal Liches now deal 15% reduced damage in higher-tier maps."),
    ("Ascendancy", "Removed the restriction preventing movement skills from triggering on hit, though mana cost is now 40 (previously 25)."),
    ("Items", "Unique flasks now restore 30% less Life over their duration (previously 20% less)."),
    ("General", "Updated tooltip wording for Fortify to clarify threshold requirements."),
]

def main() -> None:
    print(f"{'TYPE':<11} | {'DIFF':<10} | {'CATEGORY':<12} | {'NOTE'}")
    print("-" * 95)

    for category, line in SAMPLE_NOTES:
        item = classify_note(category, line)
        diff_display = item.diff_summary or "-"
        preview = line if len(line) <= 58 else line[:55] + "..."
        print(f"{item.change_type:<11} | {diff_display:<10} | {item.category:<12} | {preview}")

if __name__ == "__main__":
    main()