from pathlib import Path

LINE_LIMIT = 180
CHECKED_FOLDERS = ("src", "tests")
REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
FILES_OVER_THE_LIMIT = frozenset(
    {
        "src/genius/api.py",
        "src/genius/db.py",
        "src/genius/engine.py",
        "src/genius/places.py",
        "src/genius/turn.py",
        "tests/test_turn.py",
    }
)


def count_lines(path: Path) -> int:
    with path.open(encoding="utf-8") as source:
        return sum(1 for _ in source)


def line_counts() -> dict[str, int]:
    return {
        path.relative_to(REPOSITORY_ROOT).as_posix(): count_lines(path)
        for folder in CHECKED_FOLDERS
        for path in (REPOSITORY_ROOT / folder).rglob("*.py")
    }


def test_files_not_listed_are_within_the_limit():
    too_long = {
        name: count for name, count in line_counts().items() if count > LINE_LIMIT and name not in FILES_OVER_THE_LIMIT
    }

    assert too_long == {}


def test_listed_files_are_still_over_the_limit():
    counts = line_counts()

    no_longer_over = sorted(name for name in FILES_OVER_THE_LIMIT if counts.get(name, 0) <= LINE_LIMIT)

    assert no_longer_over == []
