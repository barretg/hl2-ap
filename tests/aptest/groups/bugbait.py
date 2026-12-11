"""Bugbait Summon: secondary fire calls friendly antlions on any map."""

from __future__ import annotations

from scenario import Group, Scenario

ON = {"bugbait_summon": True}


def build(ctx) -> list[Scenario]:
    return [
        Scenario(
            title="Bugbait Summon: antlions dig out and follow",
            map="d1_town_01", snapshot=ON,
            steps="""
                Hold the bugbait and press secondary fire: four antlions dig out of
                the ground near you, one after another. They do not attack you, they
                follow you, and they attack zombies and headcrabs.
                !pass or !fail <what happened>.
            """,
        ),
        Scenario(
            title="Bugbait Summon: never more than four",
            map="d1_town_01", snapshot=ON,
            steps="""
                Squeeze the bugbait again and again: there are never more than four.
                Kill one or two and squeeze: the missing ones are replaced, but not
                within ten seconds of the last summon. Throw the bugbait (primary
                fire): they run to where it lands.
                !pass or !fail <what happened>.
            """,
        ),
        Scenario(
            title="Bugbait Summon: at peace with rebels",
            map="d3_c17_06b", snapshot=ON,
            steps="""
                Summon antlions near rebels (or run sv_cheats 1; ent_create
                npc_citizen). Neither side attacks the other, and both fight the
                Combine (ent_create npc_combine_s if none are near).
                !pass or !fail <what happened>.
            """,
        ),
        Scenario(
            title="Bugbait Summon: Sandtraps' own antlions stay hostile",
            map="d2_coast_09", snapshot=ON,
            steps="""
                Summon antlions, then step on the sand until wild ones come. The wild
                ones still attack you; yours never do.
                !pass or !fail <what happened>.
            """,
        ),
        Scenario(
            title="Bugbait Summon: a quickload keeps them friendly",
            map="d1_town_01", snapshot=ON,
            steps="""
                Summon antlions, quicksave, quickload: the same four are there, still
                friendly, and a squeeze adds none.
                !pass or !fail <what happened>.
            """,
        ),
        Scenario(
            title="Bugbait Summon: nothing when the option is off",
            map="d1_town_01", snapshot={"bugbait_summon": False},
            steps="""
                Press secondary fire with the bugbait: it squelches as in retail and
                no antlion comes.
                !pass or !fail <what happened>.
            """,
        ),
    ]


GROUP = Group("bugbait", "Bugbait Summon", build)
