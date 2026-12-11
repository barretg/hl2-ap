"""The client: slot data and items in, the snapshot the game reads out."""

from __future__ import annotations

import asyncio
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from CommonClient import process_server_cmd
from NetUtils import NetworkItem

from ..client import launcher
from ..client.bridge import Bridge
from ..client.launcher import HalfLife2Context, outgoing_chat, publish, pump
from ..data import CHAPTERS, ITEMS, LOCATIONS

ITEM_ID = {entry["name"]: entry["id"] for entry in ITEMS}
COMPLETE_ID = {e["trigger"]["chapter"]: e["id"] for e in LOCATIONS
               if e["trigger"]["type"] == "chapter_complete"}

SLOT_DATA = {
    "campaigns": ["hl2"],
    "goal_chapters": {"hl2": "d3_breen_01"},
    "missions_required_by_campaign": {"hl2": 2},
    "starting_chapters": ["d1_canals_01"],
    "excluded_chapters": ["d1_trainstation_01"],
    "excluded_triggers": [],
    "starting_items": ["Crowbar", "HEV Suit", "Flashlight"],
    "melee_throw": True,
    "randomize_aux_power": True,
    "allow_aux_without_hev": True,
    "death_link": True,
    "death_link_amnesty": 3,
}


def item(name: str) -> SimpleNamespace:
    return SimpleNamespace(item=ITEM_ID[name])


class ClientTest(unittest.TestCase):
    def setUp(self) -> None:
        self.dir = tempfile.TemporaryDirectory()
        self.mod = Path(self.dir.name)
        (self.mod / "gameinfo.txt").write_text("x")
        os.environ["HL2AP_MOD_DIR"] = str(self.mod)
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)

        async def make() -> HalfLife2Context:
            return HalfLife2Context(None, None)

        self.ctx = self.loop.run_until_complete(make())
        self.ctx.apply_slot_data(SLOT_DATA)
        self.sent: list = []

        async def send_msgs(msgs):
            self.sent += msgs

        self.ctx.send_msgs = send_msgs

    def tearDown(self) -> None:
        os.environ.pop("HL2AP_MOD_DIR", None)
        self.loop.close()
        self.dir.cleanup()

    def snapshot(self) -> dict[str, str]:
        publish(self.ctx, force=True)
        fields = {}
        for line in (self.mod / "archipelago" / "ap_in.txt").read_text().splitlines():
            if "=" in line and not line.startswith("event="):
                key, _, value = line.partition("=")
                fields[key] = value
        return fields

    def events(self) -> list[str]:
        text = (self.mod / "archipelago" / "ap_in.txt").read_text()
        return [line.split("|")[1] + "|" + line.split("|")[2]
                for line in text.splitlines() if line.startswith("event=")]

    def connect(self, ctx: HalfLife2Context, seed: str = "A") -> None:
        ctx.slot, ctx.seed_name = 1, seed
        ctx.forget_other_slot()
        ctx.resume_item_history()
        ctx.resume_played_chapters()

    def restart(self) -> HalfLife2Context:
        async def make() -> HalfLife2Context:
            return HalfLife2Context(None, None)

        ctx = self.loop.run_until_complete(make())
        ctx.apply_slot_data(SLOT_DATA)
        self.ctx = ctx
        return ctx


class TestDeathLink(ClientTest):
    def bounce(self, data: dict) -> None:
        packet = {"cmd": "Bounced", "tags": ["DeathLink"], "data": data}
        self.loop.run_until_complete(process_server_cmd(self.ctx, packet))

    def test_own_death_is_not_received_back(self) -> None:
        """Regression: the server bounces a DeathLink to its sender too, and
        the client killed its own player with it."""
        self.connect(self.ctx)
        self.ctx.player_names = {0: "Archipelago", 1: "Gordon"}
        self.ctx.server = SimpleNamespace(socket=SimpleNamespace(closed=False))
        self.loop.run_until_complete(self.ctx.send_death("Gordon died to a hunter."))
        sent = self.sent[-1]
        self.assertEqual(sent["cmd"], "Bounce")
        self.bounce(sent["data"])
        self.snapshot()
        self.assertNotIn("DEATHLINK", " ".join(self.events()))

    def test_other_players_death_is_received(self) -> None:
        self.bounce({"time": self.ctx.last_death_link + 5, "source": "PlayerTwo",
                     "cause": "PlayerTwo fell."})
        self.snapshot()
        self.assertIn("DEATHLINK|PlayerTwo~PlayerTwo fell.", self.events())


class TestSnapshot(ClientTest):
    def test_bridges_through_the_mod_folder(self) -> None:
        self.assertEqual(self.ctx.mod_dir, str(self.mod))
        self.assertIsNotNone(self.ctx.bridge)

    def test_items_counts_and_chapters(self) -> None:
        self.ctx.receive_items({"index": 0, "items": [
            item("Crowbar"), item("HEV Suit"), item("Route Kanal Unlock"),
            item("Progressive Gravity Gun"), item("Progressive Gravity Gun"), item("Shotgun"),
        ]})
        fields = self.snapshot()
        self.assertEqual(fields["chapters"], "d1_canals_01")
        self.assertIn("Shotgun", fields["items"].split(";"))
        self.assertNotIn("Route Kanal Unlock", fields["items"])
        self.assertEqual(fields["counts"], "Progressive Gravity Gun:2")
        self.assertEqual(fields["starting"], "weapon_crowbar")
        self.assertEqual(fields["excluded"], "d1_trainstation_01")
        self.assertEqual(fields["melee_throw"], "1")
        self.assertEqual(fields["randomize_aux_power"], "1")
        self.assertEqual(fields["allow_aux_without_hev"], "1")
        self.assertEqual(fields["butterfingers_reissue"], "0")
        self.assertEqual(fields["death_link"], "1")
        self.assertEqual(fields["death_link_amnesty"], "3")

    def test_item_split_options(self) -> None:
        # Slot data without them: keys per chapter, weapons everywhere.
        fields = self.snapshot()
        self.assertEqual(fields["vehicle_keys_per_level"], "1")
        self.assertEqual(fields["weapons_per_level"], "0")
        self.ctx.apply_slot_data({**SLOT_DATA, "vehicle_keys_per_level": False,
                                  "weapons_per_level": True})
        fields = self.snapshot()
        self.assertEqual(fields["vehicle_keys_per_level"], "0")
        self.assertEqual(fields["weapons_per_level"], "1")

    def test_bugbait_summon(self) -> None:
        # Slot data without it: an older seed, so no summoning.
        self.assertEqual(self.snapshot()["bugbait_summon"], "0")
        self.ctx.apply_slot_data({**SLOT_DATA, "bugbait_summon": True})
        self.assertEqual(self.snapshot()["bugbait_summon"], "1")

    def test_absent_per_level_weapons(self) -> None:
        """An older seed's data package lacks some per-level weapon items."""
        self.ctx.apply_slot_data({**SLOT_DATA, "weapons_per_level": True})
        self.assertEqual(self.snapshot()["absent"], "")
        older = {name: id_ for name, id_ in ITEM_ID.items()
                 if name not in ("Our Benefactors Pistol", "Dark Energy SMG")}
        self.ctx.item_names.update_game(launcher.GAME_NAME, older)
        self.assertEqual(self.snapshot()["absent"], "Dark Energy SMG;Our Benefactors Pistol")
        self.ctx.apply_slot_data(SLOT_DATA)
        self.assertEqual(self.snapshot()["absent"], "")

    def test_progressive_weapons(self) -> None:
        self.assertEqual(self.snapshot()["progressive_weapons"], "0")
        self.ctx.apply_slot_data({**SLOT_DATA, "progressive_weapons": True})
        self.ctx.on_package("ReceivedItems", {"index": 0, "items": [
            item("Progressive SMG"), item("Progressive SMG"), item("Progressive Shotgun")]})
        fields = self.snapshot()
        self.assertEqual(fields["progressive_weapons"], "1")
        self.assertEqual(fields["weapons_per_level"], "0")
        self.assertEqual(set(fields["counts"].split(";")),
                         {"Progressive SMG:2", "Progressive Shotgun:1"})

    def test_resync_rebuilds_rather_than_doubles(self) -> None:
        batch = {"index": 0, "items": [item("Progressive Gravity Gun")]}
        self.ctx.receive_items(batch)
        self.ctx.receive_items(batch)
        self.assertEqual(self.ctx.counts, {"Progressive Gravity Gun": 1})

    def test_first_item_of_a_fresh_slot_fires(self) -> None:
        # The server sends no backlog to a slot with nothing yet, so the first
        # packet is live and must not be taken for one.
        self.connect(self.ctx)
        self.ctx.receive_items({"index": 0, "items": [item("Headcrab Trap")]})
        self.snapshot()
        self.assertEqual(self.events(), ["TRAP|Headcrab Trap"])

    def test_items_received_offline_fire_on_reconnect(self) -> None:
        self.connect(self.ctx)
        self.ctx.receive_items({"index": 0, "items": [item("Ammo Cache")]})
        self.connect(self.ctx)
        self.ctx.receive_items({"index": 0, "items": [
            item("Ammo Cache"), item("Headcrab Trap"), item("Crow Trap")]})
        self.snapshot()
        self.assertEqual(self.events(), ["ITEM|Ammo Cache", "TRAP|Headcrab Trap",
                                         "TRAP|Crow Trap"])

    def test_restart_never_replays(self) -> None:
        self.connect(self.ctx)
        self.ctx.receive_items({"index": 0, "items": [item("Ammo Cache")]})
        ctx = self.restart()
        self.connect(ctx)
        ctx.receive_items({"index": 0, "items": [item("Ammo Cache")]})
        self.snapshot()
        self.assertEqual(self.events(), [])
        ctx.receive_items({"index": 1, "items": [item("Medkit")]})
        self.snapshot()
        self.assertEqual(self.events(), ["ITEM|Medkit"])

    def test_a_different_slot_counts_from_zero(self) -> None:
        self.connect(self.ctx, "A")
        self.ctx.receive_items({"index": 0, "items": [item("Ammo Cache")] * 3})
        self.ctx.bridge = Bridge(self.mod / "archipelago")  # drop A's events
        self.connect(self.ctx, "B")
        self.ctx.receive_items({"index": 0, "items": [item("Crow Trap")]})
        self.snapshot()
        self.assertEqual(self.events(), ["TRAP|Crow Trap"])

    def test_run_under_way_without_a_record_skips_its_backlog(self) -> None:
        self.ctx.checked_locations = {COMPLETE_ID["d1_canals_01"]}
        self.connect(self.ctx)
        self.ctx.receive_items({"index": 0, "items": [item("Ammo Cache")]})
        self.snapshot()
        self.assertEqual(self.events(), [])
        self.ctx.receive_items({"index": 1, "items": [item("Medkit")]})
        self.snapshot()
        self.assertEqual(self.events(), ["ITEM|Medkit"])

    def test_finale_opens_on_the_seal(self) -> None:
        self.ctx.checked_locations = {COMPLETE_ID["d1_canals_01"]}
        self.ctx.sync_completed()
        self.assertNotIn("d3_breen_01", self.ctx.open_chapters)
        self.ctx.checked_locations.add(COMPLETE_ID["d1_canals_06"])
        self.ctx.sync_completed()
        self.assertIn("d3_breen_01", self.ctx.open_chapters)
        self.assertFalse(self.ctx.run_complete)
        self.ctx.completed.add("d3_breen_01")
        self.assertTrue(self.ctx.run_complete)

    def test_a_different_slot_forgets_progress(self) -> None:
        self.ctx.slot, self.ctx.seed_name = 1, "A"
        self.ctx.forget_other_slot()
        self.ctx.completed.add("d1_canals_01")
        self.ctx.forget_other_slot()
        self.assertEqual(self.ctx.completed, {"d1_canals_01"})
        self.ctx.seed_name = "B"
        self.ctx.forget_other_slot()
        self.assertEqual(self.ctx.completed, set())


class TestPump(ClientTest):
    def write_game(self, *lines: str) -> None:
        with (self.mod / "archipelago" / "ap_out.txt").open("a") as handle:
            handle.write("".join(line + "\n" for line in lines))

    def run_pump(self) -> None:
        self.ctx.server = SimpleNamespace(socket=SimpleNamespace(closed=False))
        self.loop.run_until_complete(pump(self.ctx))

    def test_checks_only_for_the_seed(self) -> None:
        self.ctx.missing_locations = {LOCATIONS[0]["id"]}
        self.ctx.checked_locations = set()
        self.write_game(f"CHECK|{LOCATIONS[0]['id']}", f"CHECK|{LOCATIONS[1]['id']}")
        self.run_pump()
        self.assertEqual(self.sent, [{"cmd": "LocationChecks", "locations": [LOCATIONS[0]["id"]]}])

    def test_retired_location_goes_with_its_stand_in(self) -> None:
        # Our Benefactors' unreachable Part 4 suit charger, in older seeds.
        old, part_4 = 8830148, 8830141
        self.assertEqual(self.ctx.retired_locations[old], part_4)
        self.ctx.missing_locations = {old, part_4}
        self.ctx.checked_locations = set()
        self.run_pump()
        self.assertEqual(self.sent, [])
        self.write_game(f"CHECK|{part_4}")
        self.run_pump()
        self.run_pump()
        self.assertEqual(self.sent, [{"cmd": "LocationChecks", "locations": [part_4, old]}])

    def test_retired_location_after_its_stand_in(self) -> None:
        old, part_4 = 8830148, 8830141
        self.ctx.missing_locations = {old}
        self.ctx.checked_locations = {part_4}
        self.run_pump()
        self.assertEqual(self.sent, [{"cmd": "LocationChecks", "locations": [old]}])

    def test_a_chapter_finished_here_is_not_remote(self) -> None:
        canals = COMPLETE_ID["d1_canals_01"]
        self.ctx.checked_locations = set()
        self.connect(self.ctx)
        self.write_game("COMPLETE|d1_canals_01")
        self.run_pump()
        self.ctx.checked_locations = {canals}
        self.run_pump()
        self.assertEqual(self.snapshot()["remote"], "")
        ctx = self.restart()
        ctx.checked_locations = {canals}
        self.connect(ctx)
        ctx.sync_completed()
        self.assertEqual(self.snapshot()["remote"], "")

    def test_a_collected_chapter_is_remote(self) -> None:
        self.ctx.checked_locations = set()
        self.connect(self.ctx)
        self.ctx.checked_locations = {COMPLETE_ID["d1_canals_01"]}
        self.run_pump()
        self.assertEqual(self.snapshot()["remote"], "d1_canals_01")
        # Played to its end after all: complete here too.
        self.write_game("COMPLETE|d1_canals_01")
        self.run_pump()
        self.assertEqual(self.snapshot()["remote"], "")

    def test_new_run_forgets_local_completions(self) -> None:
        self.ctx.checked_locations = set()
        self.connect(self.ctx)
        self.write_game("COMPLETE|d1_canals_01")
        self.run_pump()
        self.ctx.checked_locations = {COMPLETE_ID["d1_canals_01"]}
        self.assertTrue(launcher.HalfLife2CommandProcessor(self.ctx)._cmd_newrun())
        self.assertEqual(self.snapshot()["remote"], "d1_canals_01")
        ctx = self.restart()
        ctx.checked_locations = {COMPLETE_ID["d1_canals_01"]}
        self.connect(ctx)
        ctx.sync_completed()
        self.assertEqual(self.snapshot()["remote"], "d1_canals_01")

    def test_run_under_way_without_a_record_counts_as_played(self) -> None:
        self.ctx.checked_locations = {COMPLETE_ID["d1_canals_01"]}
        self.connect(self.ctx)
        self.assertEqual(self.snapshot()["remote"], "")

    def test_completions_are_per_slot(self) -> None:
        self.ctx.checked_locations = set()
        self.connect(self.ctx, "A")
        self.write_game("COMPLETE|d1_canals_01")
        self.run_pump()
        self.ctx.checked_locations = set()
        self.connect(self.ctx, "B")
        self.ctx.checked_locations = {COMPLETE_ID["d1_canals_01"]}
        self.run_pump()
        self.assertEqual(self.snapshot()["remote"], "d1_canals_01")

    def test_goal_when_every_finale_is_done(self) -> None:
        self.write_game("GOAL|d3_breen_01")
        self.run_pump()
        self.assertEqual(self.sent[-1]["cmd"], "StatusUpdate")

    def test_forgiven_deaths_stay_home(self) -> None:
        deaths = []

        async def send_death(text):
            deaths.append(text)

        self.ctx.send_death = send_death
        self.ctx.player_names = {}
        self.write_game("DEATH|Freeman|a hunter|1", "DEATH|Freeman|a hunter|0")
        self.run_pump()
        self.assertEqual(len(deaths), 1)

    def test_sent_line_from_the_scout(self) -> None:
        mine, theirs = LOCATIONS[0]["id"], LOCATIONS[1]["id"]
        self.ctx.missing_locations = {mine, theirs}
        self.ctx.checked_locations = set()
        self.ctx.slot = 1
        self.ctx.player_names = {1: "Gordon", 2: "Al|yx~V"}
        self.ctx.locations_info = {mine: NetworkItem(10, mine, 1, 0),
                                   theirs: NetworkItem(20, theirs, 2, 0)}
        self.ctx.item_names = SimpleNamespace(
            lookup_in_slot=lambda code, slot: {10: "Shotgun", 20: "Hook~shot"}[code])
        self.write_game(f"CHECK|{mine}", f"CHECK|{theirs}")
        self.run_pump()
        self.write_game(f"CHECK|{mine}")  # resent before the server confirmed
        self.run_pump()
        self.assertEqual(self.events(), ["SENT|yourself~Shotgun", "SENT|Al/yx-V~Hook-shot"])


class TestChat(unittest.TestCase):
    def test_outgoing(self) -> None:
        self.assertEqual(outgoing_chat(["Gordon", " hi "]), {"cmd": "Say", "text": "hi"})
        self.assertIsNone(outgoing_chat(["Gordon", "  "]))


class TestComponent(unittest.TestCase):
    def test_registered(self) -> None:
        from worlds.LauncherComponents import components

        self.assertTrue(any(c.display_name == "Half-Life 2 Client" for c in components))
        self.assertTrue(callable(launcher.launch))
        self.assertTrue(CHAPTERS)


class TestRegressions(ClientTest):
    def test_no_slot_data_keeps_the_finale_sealed(self) -> None:
        self.ctx.missions_required_by_campaign = {}
        self.assertNotIn("d3_breen_01", self.ctx.open_chapters)

    def test_slot_identity_uses_the_server_seed(self) -> None:
        self.ctx.slot, self.ctx.seed_name, self.ctx.server_seed_name = 3, None, "S1"
        self.assertEqual(self.ctx.slot_identity, "S1:3")

    def test_slot_identity_without_server_seed_name(self) -> None:
        # Released AP clients have no `server_seed_name`.
        del self.ctx.server_seed_name
        self.ctx.slot, self.ctx.seed_name = 3, "S1"
        self.assertEqual(self.ctx.slot_identity, "S1:3")

    def test_launcher_links_connect(self) -> None:
        from CommonClient import handle_url_arg

        parser = launcher.get_base_parser()
        parser.add_argument("--moddir", default="")
        parser.add_argument("url", nargs="?")
        args = handle_url_arg(parser.parse_args(["archipelago://Gordon:pw@host:1234"]), parser)
        self.assertEqual((args.connect, args.name, args.password), ("Gordon:pw@host:1234", "Gordon", "pw"))
        self.assertIs(launcher.handle_url_arg, handle_url_arg)
