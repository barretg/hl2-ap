"""The SDK checkout and the patches: whichever side is behind is updated, and
nothing is touched when that is unclear."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import sdk_patches  # noqa: E402

HOOK = sdk_patches.HOOK_FILES[0]
COMPAT = "src/compat.cpp"


@pytest.fixture
def sdk(tmp_path: Path) -> Path:
    root = tmp_path / "sdk"
    for name in (HOOK, COMPAT):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text("stock\n")
    for args in (["init", "-q"], ["add", "."],
                 ["-c", "user.name=t", "-c", "user.email=t@example.invalid",
                  "-c", "commit.gpgsign=false", "commit", "-qm", "stock"]):
        subprocess.run(["git", "-C", str(root), *args], check=True)
    return root


@pytest.fixture
def game(tmp_path: Path, sdk: Path) -> Path:
    """Patches and checkout synced at "one"."""
    folder = tmp_path / "game"
    edit(sdk, "one")
    sdk_patches.sync(sdk, folder, regenerate=True)
    return folder


def edit(sdk: Path, text: str) -> None:
    for name in (HOOK, COMPAT):
        (sdk / name).write_text(text + "\n")


def state(sdk: Path) -> list[str]:
    return [(sdk / name).read_text().strip() for name in (HOOK, COMPAT)]


def pull(sdk: Path, game: Path, text: str) -> None:
    """New patches arrive while the checkout stays where it was."""
    before = state(sdk)[0]
    edit(sdk, text)
    sdk_patches.write_patches(game, sdk_patches.build(sdk))
    edit(sdk, before)


def test_pulled_patches_reach_the_checkout(sdk: Path, game: Path) -> None:
    for text in ("two", "three"):
        pull(sdk, game, text)
        patches = sdk_patches.read_patches(game)
        sdk_patches.sync(sdk, game)
        assert state(sdk) == [text, text]
        assert sdk_patches.read_patches(game) == patches


def test_unpatched_checkout_is_patched(sdk: Path, game: Path) -> None:
    edit(sdk, "stock")
    sdk_patches.sync(sdk, game)
    assert state(sdk) == ["one", "one"]


def test_checkout_edits_reach_the_patches(sdk: Path, game: Path) -> None:
    edit(sdk, "mine")
    sdk_patches.sync(sdk, game)
    assert state(sdk) == ["mine", "mine"]
    assert all("+mine" in text for text in sdk_patches.read_patches(game))


@pytest.mark.parametrize("synced_before", [True, False])
def test_unclear_changes_nothing(sdk: Path, game: Path, synced_before: bool) -> None:
    pull(sdk, game, "theirs")
    if synced_before:
        edit(sdk, "mine")
    else:
        for path in (sdk / ".git" / "hl2ap-patches").iterdir():
            path.unlink()
        path.parent.rmdir()
    before = state(sdk), sdk_patches.read_patches(game)
    with pytest.raises(SystemExit):
        sdk_patches.sync(sdk, game)
    assert (state(sdk), sdk_patches.read_patches(game)) == before


def test_bad_patch_leaves_the_checkout(sdk: Path, game: Path) -> None:
    hooks, compat = sdk_patches.read_patches(game)
    sdk_patches.write_patches(game, (hooks.replace("-stock", "-other"), compat))
    with pytest.raises(SystemExit):
        sdk_patches.sync(sdk, game)
    assert state(sdk) == ["one", "one"]
