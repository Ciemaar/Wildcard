"""Check that Claude's and Antigravity's instructions match or differ on purpose.

Claude Code reads skills from `.claude/skills/`, Antigravity from
`.agents/skills/`. A difference is deliberate only if it is recorded here with
its reason. This cannot catch instruction files outside the locations below, or
a passage in a shared file that is meant for one agent; review must.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLAUDE_SKILLS = ".claude/skills"
AGENTS_SKILLS = ".agents/skills"

# Skill name -> why it is on one side only, or differs between the two.
SKILL_DIFFERENCES: dict[str, str] = {}

# Instruction files every agent loads.
SHARED_FILES: set[str] = {"AGENTS.md"}

# Instruction file -> why only one agent loads it, or why it differs.
FILE_DIFFERENCES: dict[str, str] = {
    ".claude/reference/local-conventions.md": (
        "Read by path by the Claude workflow plugin and by unit prompts; "
        "no agent needs its own copy."
    ),
}

# Pairs of instruction files that must have identical content.
MATCHING_FILES: list[tuple[str, str]] = []


def skill_contents(root: Path, location: str) -> dict[str, dict[str, bytes]]:
    """Map each skill in a location to its files, following symlinks."""
    base = root / location
    if not base.is_dir():
        return {}
    return {
        skill.name: {
            path.relative_to(skill).as_posix(): path.read_bytes()
            for path in skill.rglob("*", recurse_symlinks=True)
            if path.is_file()
        }
        for skill in base.iterdir()
        if skill.is_dir()
    }


def skill_problems(root: Path, recorded: dict[str, str]) -> list[str]:
    """List unrecorded skill differences and stale skill records."""
    claude = skill_contents(root, CLAUDE_SKILLS)
    agents = skill_contents(root, AGENTS_SKILLS)
    differing = {
        name
        for name in claude.keys() | agents.keys()
        if claude.get(name) != agents.get(name)
    }
    return [
        f"unrecorded skill difference: {name}"
        for name in sorted(differing - recorded.keys())
    ] + [f"stale skill record: {name}" for name in sorted(recorded.keys() - differing)]


def instruction_files(root: Path) -> set[str]:
    """Find instruction files outside the skill directories."""
    found = {
        name
        for name in ("AGENTS.md", "CLAUDE.md", "GEMINI.md")
        if (root / name).exists()
    }
    for directory in (".claude", ".agents"):
        for path in (root / directory).rglob("*.md", recurse_symlinks=True):
            relative = path.relative_to(root)
            if relative.parts[1] not in {"skills", "worktrees"}:
                found.add(relative.as_posix())
    return found


def counterpart(name: str) -> str | None:
    """Return the other agent's path for a file, if the layout implies one."""
    for own, other in ((".claude/", ".agents/"), (".agents/", ".claude/")):
        if name.startswith(own):
            return other + name.removeprefix(own)
    return {"CLAUDE.md": "GEMINI.md", "GEMINI.md": "CLAUDE.md"}.get(name)


def file_problems(
    root: Path,
    shared: set[str],
    recorded: dict[str, str],
    matching: list[tuple[str, str]],
) -> list[str]:
    """List unrecorded, stale and mismatched instruction files."""
    found = instruction_files(root)
    paired = {name for pair in matching for name in pair}
    problems = [
        f"unrecorded instruction file: {name}"
        for name in sorted(found - shared - recorded.keys() - paired)
    ]
    problems += [f"missing shared file: {name}" for name in sorted(shared - found)]
    for name in sorted(recorded):
        other = counterpart(name)
        if not (root / name).is_file():
            problems.append(f"stale record, file is gone: {name}")
        elif (
            other is not None
            and (root / other).is_file()
            and (root / name).read_bytes() == (root / other).read_bytes()
        ):
            problems.append(f"stale record, no longer differs: {name}")
    for left, right in matching:
        paths = (root / left, root / right)
        if not all(path.is_file() for path in paths):
            problems.append(f"missing half of matching pair: {left}, {right}")
        elif paths[0].read_bytes() != paths[1].read_bytes():
            problems.append(f"files should match: {left}, {right}")
    return problems


def test_skills_match_or_are_recorded() -> None:
    """Every skill difference is recorded, and every record is current."""
    assert skill_problems(ROOT, SKILL_DIFFERENCES) == []


def test_instruction_files_match_or_are_recorded() -> None:
    """Every one-agent instruction file is recorded, and records are current."""
    assert file_problems(ROOT, SHARED_FILES, FILE_DIFFERENCES, MATCHING_FILES) == []


def test_every_record_has_a_reason() -> None:
    """A record without a reason does not document anything."""
    records = SKILL_DIFFERENCES | FILE_DIFFERENCES
    assert [name for name, reason in records.items() if not reason.strip()] == []


def test_skill_check_detects_each_failure(tmp_path: Path) -> None:
    """One-sided, differing and stale skills are reported; symlinks match."""
    claude = tmp_path / CLAUDE_SKILLS
    agents = tmp_path / AGENTS_SKILLS
    for skill in (claude / "alone", claude / "differs", claude / "linked"):
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text("one")
    (agents / "differs").mkdir(parents=True)
    (agents / "differs" / "SKILL.md").write_text("two")
    (agents / "linked").symlink_to("../../.claude/skills/linked")

    assert skill_problems(tmp_path, {"linked": "stale", "gone": "stale"}) == [
        "unrecorded skill difference: alone",
        "unrecorded skill difference: differs",
        "stale skill record: gone",
        "stale skill record: linked",
    ]
    assert skill_problems(tmp_path, {"alone": "why", "differs": "why"}) == []


def test_file_check_detects_each_failure(tmp_path: Path) -> None:
    """Unrecorded, stale and mismatched files are reported."""
    for name, text in {
        "CLAUDE.md": "one",
        "GEMINI.md": "two",
        ".claude/same.md": "same",
        ".agents/same.md": "same",
    }.items():
        path = tmp_path / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(text)

    assert file_problems(
        tmp_path,
        shared=set(),
        recorded={".claude/same.md": "stale", ".claude/gone.md": "stale"},
        matching=[("CLAUDE.md", "GEMINI.md")],
    ) == [
        "unrecorded instruction file: .agents/same.md",
        "stale record, file is gone: .claude/gone.md",
        "stale record, no longer differs: .claude/same.md",
        "files should match: CLAUDE.md, GEMINI.md",
    ]
