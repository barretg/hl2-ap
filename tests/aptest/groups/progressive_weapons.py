"""`weapons_per_level: progressive`: a gun's first item is the gun, its second
the alt fire."""

from __future__ import annotations

from scenario import Group, Scenario

from ._helpers import source_at

PROGRESSIVE = {"progressive_weapons": True}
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
