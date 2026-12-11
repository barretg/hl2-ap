"""Keep `game/sdk.patch` and `game/sdk-compat.patch` in step with the SDK checkout.

Every file changed in `../source-sdk-2013` belongs to exactly one patch:
`HOOK_FILES` (behaviour: the hooks into our code, and what the retail game
needs of the client) go to `sdk.patch`, everything else (build fixes, no
behaviour change) to `sdk-compat.patch`. A file carrying both kinds (the
client's `clientmode_shared.cpp`) goes whole into `sdk.patch`, which applies
after compat.

The patches last synced are remembered in the checkout's .git folder, which
tells which side moved when the two differ:
  - the patches did (commits were pulled), or the checkout is unpatched: the
    checkout is brought up to the patches
  - the checkout did (a hook was edited there): the patches are regenerated
  - both did, or nothing is remembered: stops and changes nothing

`--regenerate` writes the patches from the checkout regardless. `--check`
changes nothing and fails if the two differ.

Usage:
    python tools/sdk_patches.py [--check | --regenerate] [--sdk ../source-sdk-2013]
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DEFAULT_SDK = REPO.parent / "source-sdk-2013"
GAME = REPO / "game"
PATCHES = ("sdk.patch", "sdk-compat.patch")

HOOK_FILES = [
    "src/game/client/clientmode_shared.cpp",
    "src/game/client/hud_basechat.cpp",
    "src/game/client/hud_closecaption.cpp",
    "src/game/server/EnvMessage.cpp",
    "src/game/server/ai_networkmanager.cpp",
    "src/game/server/basecombatcharacter.cpp",
    "src/game/server/client.cpp",
    "src/game/server/hl2/func_recharge.cpp",
    "src/game/server/hl2/hl2_player.cpp",
    "src/game/server/hl2/item_healthkit.cpp",
    "src/game/server/hl2/item_suit.cpp",
    "src/game/server/hl2/npc_BaseZombie.cpp",
    "src/game/server/hl2/npc_antlion.cpp",
    "src/game/server/hl2/npc_combine.cpp",
    "src/game/server/hl2/vehicle_airboat.cpp",
    "src/game/server/hl2/vehicle_jeep.cpp",
    "src/game/server/hl2/weapon_bugbait.cpp",
    "src/game/server/hl2/weapon_crowbar.h",
    "src/game/server/hl2/weapon_physcannon.cpp",
    "src/game/server/player.cpp",
    "src/game/server/triggers.cpp",
    "src/game/shared/basecombatweapon_shared.cpp",
    "src/tier1/KeyValues.cpp",
    "src/vgui2/vgui_controls/AnimationController.cpp",
]


def git(sdk: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(sdk), *args], check=True, capture_output=True,
                          text=True, encoding="latin-1").stdout


def build(sdk: Path) -> tuple[str, str]:
    changed = [line for line in git(sdk, "diff", "--name-only").splitlines() if line]
    hooks = [f for f in HOOK_FILES if f in changed]
    compat = sorted(set(changed) - set(HOOK_FILES))
    return (git(sdk, "diff", "--", *hooks) if hooks else "",
            git(sdk, "diff", "--", *compat) if compat else "")


def content(patches: tuple[str, str]) -> list[str]:
    """The patches without blob hashes, whose length varies between clones."""
    return [line for text in patches for line in text.splitlines()
            if not line.startswith("index ")]


def read_patches(folder: Path) -> tuple[str, str]:
    hooks, compat = (
        (folder / name).read_text(encoding="latin-1") if (folder / name).is_file() else ""
        for name in PATCHES)
    return hooks, compat


def write_patches(folder: Path, patches: tuple[str, str]) -> None:
    folder.mkdir(exist_ok=True)
    for name, text in zip(PATCHES, patches):
        (folder / name).write_text(text, encoding="latin-1")


def apply(sdk: Path, patches: tuple[str, str], *args: str) -> None:
    text = "".join(patches)
    if text:
        subprocess.run(["git", "-C", str(sdk), "apply", "--whitespace=nowarn", *args],
                       input=text, check=True, text=True, encoding="latin-1")


def patch_checkout(sdk: Path, current: tuple[str, str], wanted: tuple[str, str]) -> None:
    """Swap the checkout's `current` changes for `wanted`, or leave it as it was."""
    apply(sdk, current, "-R")
    try:
        apply(sdk, wanted)
    except subprocess.CalledProcessError:
        apply(sdk, current)
        raise


def sync(sdk: Path, game: Path, regenerate: bool = False) -> str:
    """Bring the side that is behind up to date; SystemExit if that is unclear."""
    remembered = Path(git(sdk, "rev-parse", "--absolute-git-dir").strip()) / "hl2ap-patches"
    checkout, repo = build(sdk), read_patches(game)
    base = read_patches(remembered) if remembered.is_dir() else None

    if regenerate:
        write_patches(game, checkout)
        done = "patches regenerated from the SDK checkout"
    elif content(checkout) == content(repo):
        done = "SDK checkout is up to date with the patches"
    elif not any(checkout) or (base and content(checkout) == content(base)):
        try:
            patch_checkout(sdk, checkout, repo)
        except subprocess.CalledProcessError:
            raise SystemExit(f"the patches do not apply to {sdk}; it was left as it was")
        done = "SDK checkout updated to the patches"
    elif base and content(repo) == content(base):
        write_patches(game, checkout)
        done = "patches regenerated from the SDK checkout"
    else:
        why = ("both changed since they were last synced" if base else
               "they have never been synced here, so which one is newer is unknown")
        raise SystemExit(
            f"{sdk} and game/*.patch differ, and {why}. Nothing was changed.\n"
            f"  to keep the patches and drop the checkout's edits: "
            f"git -C {sdk} checkout . and run this again\n"
            f"  to keep the checkout and overwrite the patches: "
            f"python tools/sdk_patches.py --regenerate")
    write_patches(remembered, build(sdk))
    return done


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sdk", type=Path, default=DEFAULT_SDK)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--regenerate", action="store_true")
    args = parser.parse_args(argv)
    if args.check:
        if content(build(args.sdk)) == content(read_patches(GAME)):
            return 0
        print(f"{args.sdk} and game/*.patch differ")
        return 1
    print(sync(args.sdk, GAME, args.regenerate))
    return 0


if __name__ == "__main__":
    sys.exit(main())
