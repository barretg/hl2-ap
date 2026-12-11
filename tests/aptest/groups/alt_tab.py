"""Reproducing a reported crash: tabbed out of the game in Our Benefactors' pod.

First suspects: the arrival warp save, whose thumbnail renders the scene and
reads it back even with the window out of focus, and the level load itself.
The player's dump then put the crash in the hub's first frames after the
chapter's exit (the scenarios from "Control: Our Benefactors' exit"). Delays are on the server's event queue, so each thing happens
while the tester is away. Not part of `playtest`: these may crash the game.
"""

from __future__ import annotations

from scenario import Group, Scenario

# Into d3_citadel_01's trigger to d3_citadel_02, where the map seats the
# player in a pod by itself. Moved there after 25 s.
TO_POD_RIDE = ["sv_cheats 1", "god",
               'ent_fire !player AddOutput "origin 11368 5888 -1672" 25']
SAVE_TABBED = ["sv_cheats 1", "god",
               "ent_create point_servercommand targetname aptest_cmd",
               'ent_fire aptest_cmd Command "save aptest_alt_tab" 25']

# The chapter's exit (to d3_breen_01) fired after 25 s; the run goes to the hub.
OB_EXIT = ["sv_cheats 1", "god",
           "ent_fire cit05_to_breen01_changelevel ChangeLevel 0 25"]
# Into Route Kanal's exit to Water Hazard after 25 s.
KANAL_EXIT = ["sv_cheats 1", "god",
              'ent_fire !player AddOutput "origin -4160 -2304 -416" 25']


def build(ctx) -> list[Scenario]:
    reached = ctx.checkdata.reached
    return [
        Scenario(
            title="Control: into the pod ride without tabbing out",
            map="d3_citadel_01", setup=TO_POD_RIDE, connected=False,
            steps="""
                Use exclusive fullscreen (not borderless) for this whole group.
                Stay in the game: about 25 seconds after arriving, d3_citadel_02 loads and you
                are in a pod. The client reads as disconnected, so no warp save.
                !pass, or !fail <what happened> if the level never changed.
            """,
        ),
        Scenario(
            title="Tabbed out: a save with its thumbnail, no level load",
            map="d3_citadel_02", setup=SAVE_TABBED, connected=False,
            steps="""
                Alt-tab out now and stay out 45 seconds. A named save runs at 25.
                Tab back in. A crash here blames the save's thumbnail.
                !pass if it survived and save/aptest_alt_tab.sav is new, else !fail
                <crashed while out, or on return>.
            """,
        ),
        Scenario(
            title="Tabbed out: the level load alone, no warp save",
            map="d3_citadel_01", setup=TO_POD_RIDE, connected=False,
            steps="""
                Alt-tab out now and stay out a minute. d3_citadel_02 loads at 25 seconds.
                The client reads as disconnected, so no warp save follows.
                Tab back in. A crash here blames the engine's load, not our save.
                !pass if you are in the pod, else !fail <crashed while out, or on
                return>.
            """,
        ),
        Scenario(
            title="Tabbed out: the level load, then our warp save",
            map="d3_citadel_01", setup=TO_POD_RIDE,
            expect=[reached("d3_citadel_02")],
            steps="""
                As the player reported it. Wait 5 seconds (this map takes its own warp
                save), then alt-tab out and stay out a minute. d3_citadel_02 loads at 25
                seconds and its warp save follows. Tab back in.
                On a redo, first delete save/apw_*_d3_citadel_02.*: the save is only
                taken when there is none.
                !pass if you are in the pod and that save exists, else !fail <crashed
                while out, or on return; whether the .sav and .tga exist>.
            """,
        ),
        Scenario(
            title="Tabbed out: the whole pod ride into d3_citadel_03",
            map="d3_citadel_02", setup=["sv_cheats 1", "god"],
            expect=[reached("d3_citadel_02"), reached("d3_citadel_03")],
            steps="""
                The ride's real end. On a redo, first delete save/apw_*_d3_citadel_03.*.
                Wait for this map's own warp save (5 seconds), then alt-tab out until
                the ride is over, a few minutes. Tab back in.
                !pass if you are in d3_citadel_03, else !fail <crashed while out, or
                on return; whether the .sav and .tga exist>.
            """,
        ),
        # From a player's crash dump (v0.1.3, Windows): vphysics faulted in the
        # hub's first physics frames, right after Our Benefactors' exit sent
        # the run there. That one shutdown read "Server shutting down" where
        # every earlier exit to the hub read "Disconnect by user".
        Scenario(
            title="Control: Our Benefactors' exit to the hub, in focus",
            map="d3_citadel_05", setup=OB_EXIT, expect=[ctx.checkdata.complete("d3_citadel_01")],
            expect_complete=["d3_citadel_01"],
            steps="""
                Stay in the game. About 25 seconds after arriving the chapter's exit
                fires, chat says Our Benefactors complete, and the hub loads.
                !pass if the hub loaded and you can move, else !fail <what happened>.
            """,
        ),
        Scenario(
            title="Tabbed out: Our Benefactors' exit to the hub",
            map="d3_citadel_05", setup=OB_EXIT, expect=[ctx.checkdata.complete("d3_citadel_01")],
            expect_complete=["d3_citadel_01"],
            steps="""
                Alt-tab out now and stay out a minute. The exit fires at 25 seconds
                and the hub loads while you are away. Tab back in.
                !pass if you are in the hub, else !fail <crashed while out, or on
                return>.
            """,
        ),
        Scenario(
            title="Tabbed out: another chapter's exit to the hub",
            map="d1_canals_05", setup=KANAL_EXIT, expect=[ctx.checkdata.complete("d1_canals_01")],
            expect_complete=["d1_canals_01"],
            steps="""
                Route Kanal's exit, on foot. Alt-tab out now and stay out a minute.
                You are moved into the exit at 25 seconds and the hub loads. Tab back
                in. A crash here means any chapter exit while tabbed out, not the
                Citadel.
                !pass if you are in the hub, else !fail <crashed while out, or on
                return>.
            """,
        ),
        Scenario(
            title="Tabbed out: Breen's pod ride into the chapter's exit",
            map="d3_citadel_05", setup=["sv_cheats 1", "god"],
            expect=[ctx.checkdata.complete("d3_citadel_01")],
            expect_complete=["d3_citadel_01"],
            steps="""
                As the player reported it. Play to the end of the map and get into
                the pod to Breen's office. Once it is moving, alt-tab out until the
                ride is over and the hub has loaded, a few minutes. Tab back in.
                !pass if you are in the hub, else !fail <crashed while out, or on
                return>.
            """,
        ),
    ]


GROUP = Group("alt_tab", "crash repro: tabbed out during the Citadel pod ride", build,
              needs_checkdata=True)
