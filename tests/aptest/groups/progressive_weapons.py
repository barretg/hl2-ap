"""`progressive_weapons`: a gun's first item is the gun, its second the alt
fire. With `weapons_per_level` too, the guns are per chapter and each alt fire
is one item for every chapter."""

from __future__ import annotations

from scenario import Group, Scenario

from ._helpers import source_at

PROGRESSIVE = {"progressive_weapons": True}
BOTH = {"progressive_weapons": True, "weapons_per_level": True}
# (item, its alt fire, what secondary needs before it can fire)
GUNS = [
    ("Progressive SMG", "a grenade",
     "Type !item Ammo Cache for a grenade to fire."),
    ("Progressive Pulse Rifle", "an energy ball",
     "Type !item Ammo Cache for an energy ball to fire."),
    ("Progressive Shotgun", "both barrels at once", "Load at least two shells."),
    ("Progressive Crossbow", "the zoom", "Try it while it reloads as well."),
]


def build(ctx) -> list[Scenario]:
    smg = source_at(ctx.checkdata, "SMG", "d1_canals_03")
    scenarios = [
        Scenario(
            title="Progressive weapons: no copy, no gun",
            map="d1_canals_03", pos=smg.position, snapshot=PROGRESSIVE,
            take=["Progressive SMG"],
            steps="""
                You hold SMG, which counts for nothing here: there is no SMG in your
                weapons. One lies here: walk over it. Refused, naming Progressive SMG.
                !give Progressive SMG: the SMG is in your weapons.
                !pass or !fail <what happened>.
            """,
        ),
    ]
    for item, alt_fire, setup in GUNS:
        gun = item.removeprefix("Progressive ")
        scenarios.append(Scenario(
            title=f"{item}: the second copy is the alt fire",
            map="d1_canals_03", snapshot=PROGRESSIVE, counts={item: 1},
            steps=f"""
                Take out the {gun}. {setup} Primary fire and reload work.
                Secondary fire does nothing, and chat says the alt fire needs
                another {item} (once, not every press). Hold secondary and press
                primary: it still shoots. !give {item}: secondary fire is
                {alt_fire}. !pass or !fail <what happened>.
            """,
        ))
        scenarios.append(Scenario(
            title=f"Per-level {gun}: one alt fire item for every chapter",
            map="d1_canals_03", snapshot=BOTH, take=[f"{gun} Alt Fire"],
            steps=f"""
                You hold every chapter's {gun} but not {gun} Alt Fire. Take out the
                {gun}. {setup} Primary fire works; secondary does nothing, and chat
                says {gun} Alt Fire was not received. !give {gun} Alt Fire:
                secondary fire is {alt_fire}. !warp Highway 17: it works there too.
                !pass or !fail <what happened>.
            """,
        ))
    scenarios.append(Scenario(
        title="Per-level weapons: an alt fire item is not the gun",
        map="d1_canals_03", pos=smg.position, snapshot=BOTH, take=["Route Kanal SMG"],
        steps="""
            You hold SMG Alt Fire and every chapter's SMG but Route Kanal's: there is
            no SMG in your weapons. One lies here: walk over it. Refused, naming
            Route Kanal SMG. !give Route Kanal SMG: the SMG is in your weapons and
            its grenade launcher works. !pass or !fail <what happened>.
        """,
    ))
    scenarios.append(Scenario(
        title="Progressive weapons: other secondary fire is untouched",
        map="d1_town_01", snapshot=PROGRESSIVE,
        counts={item: 1 for item, _, _ in GUNS},
        steps="""
            Every gun is at its first copy. The gravity gun still grabs with
            secondary, and a grenade is still lobbed with it.
            !pass or !fail <what happened>.
        """,
    ))
    return scenarios


GROUP = Group("progressive_weapons", "guns whose alt fire is a second item", build,
              needs_checkdata=True)
