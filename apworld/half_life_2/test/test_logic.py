from __future__ import annotations

from BaseClasses import CollectionState, ItemClassification
from Options import OptionError

from ..data import AUX_POWER, CHAPTERS_BY_KEY
from ..items import filler_items, trap_items, unlock_item_for_chapter
from ..rules import gate_rule
from . import HalfLife2TestBase

GRAVITY_GUN = "Progressive Gravity Gun"


def everything_but(test: HalfLife2TestBase, *names: str) -> None:
    """Collect every pool item except all copies of `names`."""
    test.collect([item for item in test.multiworld.itempool
                  if item.player == test.player and item.name not in names])


class TestDefaults(HalfLife2TestBase):
    def test_pool_matches_locations(self) -> None:
        unfilled = [l for l in self.multiworld.get_locations(self.player) if l.item is None]
        pool = [i for i in self.multiworld.itempool if i.player == self.player]
        self.assertEqual(len(unfilled), len(pool))

    def test_bugbait_required_after_sandtraps_check(self) -> None:
        bugbait = [i for i in self.multiworld.itempool if i.name == "Bugbait"]
        self.assertTrue(bugbait)
        self.assertTrue(all(i.advancement for i in bugbait))
        everything_but(self, "Bugbait")
        self.assertTrue(self.can_reach_location("First Bugbait"))
        self.assertFalse(self.can_reach_region("d2_coast_12"))
        self.assertTrue(self.can_reach_region("d2_prison_02"))
        self.collect(bugbait[0])
        self.assertTrue(self.can_reach_region("d2_coast_12"))

    def test_four_gravity_gun_stages(self) -> None:
        names = [i.name for i in self.multiworld.itempool]
        self.assertEqual(names.count(GRAVITY_GUN), 4)

    def test_point_insertion_included(self) -> None:
        self.assertNotIn("d1_trainstation_01", self.world.excluded_chapters)
        names = {l.name for l in self.multiworld.get_locations(self.player)}
        self.assertTrue(any(n.startswith("Point Insertion:") for n in names))

    def test_starting_items_precollected(self) -> None:
        held = {i.name for i in self.multiworld.precollected_items[self.player]}
        self.assertTrue({"Crowbar", "HEV Suit", "Flashlight"} <= held)
        self.assertIn(unlock_item_for_chapter[self.world.starting_chapter], held)
        pool = {i.name for i in self.multiworld.itempool}
        self.assertFalse({"Crowbar", "HEV Suit", "Flashlight", "Melee Throw"} & pool)

    def test_starting_chapter_has_no_gate(self) -> None:
        self.assertFalse(CHAPTERS_BY_KEY[self.world.starting_chapter].get("gates"))

    def test_dark_energy_needs_stage_three(self) -> None:
        everything_but(self, GRAVITY_GUN)
        self.assertFalse(self.can_reach_region("d3_breen_01"))
        self.assertFalse(self.can_reach_region("d3_citadel_04"))
        self.assertTrue(self.can_reach_region("d3_citadel_03"))
        for _ in range(3):
            self.collect(self.get_item_by_name(GRAVITY_GUN))
        self.assertTrue(self.can_reach_region("d3_citadel_04"))
        self.assertTrue(self.can_reach_location("Dark Energy: Complete"))

    def test_citadel_chargers_past_the_ball_gate(self) -> None:
        everything_but(self, GRAVITY_GUN)
        for _ in range(2):
            self.collect(self.get_item_by_name(GRAVITY_GUN))
        self.assertTrue(self.can_reach_location("Our Benefactors: Suit Charger 1 (Part 3)"))
        self.assertFalse(self.can_reach_location("Our Benefactors: Suit Charger 2 (Part 3)"))
        self.assertFalse(self.can_reach_location("Our Benefactors: Suit Charger 3 (Part 3)"))
        self.collect(self.get_item_by_name(GRAVITY_GUN))
        self.assertTrue(self.can_reach_location("Our Benefactors: Suit Charger 2 (Part 3)"))
        self.assertBeatable(True)

    def test_citadel_soldiers_need_ranged_or_stage_four(self) -> None:
        ranged = ["Pistol", ".357 Magnum", "SMG", "Pulse Rifle", "Shotgun", "Crossbow"]
        everything_but(self, GRAVITY_GUN, *ranged)
        for _ in range(3):
            self.collect(self.get_item_by_name(GRAVITY_GUN))
        self.assertTrue(self.can_reach_region("d3_citadel_03"))
        self.assertFalse(self.can_reach_region("d3_citadel_04"))
        self.collect_by_name("Crossbow")
        self.assertTrue(self.can_reach_region("d3_citadel_04"))
        self.remove_by_name("Crossbow")
        self.collect(self.get_item_by_name(GRAVITY_GUN))
        self.assertTrue(self.can_reach_region("d3_citadel_04"))

    def test_super_gravity_gun_check_below_stage_three(self) -> None:
        everything_but(self, GRAVITY_GUN)
        for _ in range(2):
            self.collect(self.get_item_by_name(GRAVITY_GUN))
        self.assertTrue(self.can_reach_location("First Super Gravity Gun"))

    def test_super_gravity_gun_check_needs_a_gun(self) -> None:
        # The field has nothing to charge at stage 0, so no check is sent.
        everything_but(self, GRAVITY_GUN)
        self.assertTrue(self.can_reach_region("d3_citadel_03"))
        self.assertFalse(self.can_reach_location("First Super Gravity Gun"))
        self.collect(self.get_item_by_name(GRAVITY_GUN))
        self.assertTrue(self.can_reach_location("First Super Gravity Gun"))

    def test_gravity_gun_strict_from_ravenholm(self) -> None:
        everything_but(self, GRAVITY_GUN)
        self.assertTrue(self.can_reach_location("Black Mesa East: Complete"))
        self.assertFalse(self.can_reach_region("d1_town_01"))
        self.collect(self.get_item_by_name(GRAVITY_GUN))
        self.assertTrue(self.can_reach_region("d1_town_01"))

    def test_highway_17_strict_gravity_gun(self) -> None:
        everything_but(self, GRAVITY_GUN)
        self.assertFalse(self.can_reach_region("d2_coast_01"))

    def test_vehicle_keys(self) -> None:
        everything_but(self, "Airboat Keys", "Buggy Keys")
        self.assertFalse(self.can_reach_region("d1_canals_06"))
        self.assertTrue(self.can_reach_region("d2_coast_01"))
        self.assertFalse(self.can_reach_region("d2_coast_03"))
        self.assertTrue(self.can_reach_region("d1_canals_05"))
        self.assertFalse(self.can_reach_location("Route Kanal: Complete"))
        self.collect_by_name("Airboat Keys")
        self.assertTrue(self.can_reach_region("d1_canals_06"))
        self.assertTrue(self.can_reach_location("Route Kanal: Complete"))

    def test_one_key_per_vehicle(self) -> None:
        names = [i.name for i in self.multiworld.itempool]
        self.assertEqual(names.count("Airboat Keys"), 1)
        self.assertEqual(names.count("Buggy Keys"), 1)
        self.assertFalse({"Route Kanal Boat Keys", "Sandtraps Buggy Keys"} & set(names))

    def test_car_keys_strict(self) -> None:
        everything_but(self, "Buggy Keys")
        self.assertFalse(self.can_reach_region("d2_coast_03"))
        self.assertFalse(self.can_reach_region("d2_coast_10"))
        self.collect_by_name("Buggy Keys")
        self.assertTrue(self.can_reach_region("d2_coast_10"))

    def test_airboat_gun(self) -> None:
        everything_but(self, "Airboat Gun")
        self.assertTrue(self.can_reach_region("d1_canals_12"))
        self.assertFalse(self.can_reach_region("d1_canals_13"))
        self.assertFalse(self.can_reach_location("Water Hazard: Complete"))

    def test_strict_firepower(self) -> None:
        firearms = ["Pistol", ".357 Magnum", "SMG", "Pulse Rifle", "Shotgun", "Crossbow"]
        everything_but(self, *firearms)
        self.assertFalse(self.can_reach_region("d1_canals_01"))
        self.assertTrue(self.can_reach_region("d1_eli_01"))

    def test_sandtraps_battery(self) -> None:
        everything_but(self, "Buggy Gun", "RPG")
        self.assertTrue(self.can_reach_region("d2_coast_09"))
        self.assertFalse(self.can_reach_region("d2_coast_10"))
        self.collect_by_name("Buggy Gun")
        self.assertTrue(self.can_reach_region("d2_coast_10"))

    def test_buggy_gun_needs_its_buggy(self) -> None:
        rule = gate_rule(self.world, {"any": ["sandtraps battery"]}, "d2_coast_09")
        state = CollectionState(self.multiworld)
        state.collect(self.get_item_by_name("Buggy Gun"), True)
        self.assertFalse(rule(state))
        state.collect(self.get_item_by_name("Buggy Keys"), True)
        self.assertTrue(rule(state))

    def test_ravenholm_firepower(self) -> None:
        everything_but(self, "Shotgun", ".357 Magnum", "Pulse Rifle", "Crossbow")
        self.assertTrue(self.can_reach_region("d1_eli_01"))
        self.assertFalse(self.can_reach_region("d1_town_01"))
        self.collect_by_name("Shotgun")
        self.assertTrue(self.can_reach_region("d1_town_01"))


class TestLoose(HalfLife2TestBase):
    options = {"logic_difficulty": "loose"}

    def test_firepower_dropped(self) -> None:
        everything_but(self, "Pistol", ".357 Magnum", "SMG", "Pulse Rifle", "Shotgun",
                       "Crossbow")
        self.assertTrue(self.can_reach_region("d3_c17_02"))

    def test_water_hazard_barrels_need_range(self) -> None:
        ranged = ["Pistol", ".357 Magnum", "SMG", "Pulse Rifle", "Shotgun", "Crossbow",
                  "Grenade", "RPG", "Airboat Gun"]
        everything_but(self, *ranged)
        self.assertFalse(self.can_reach_region("d1_canals_06"))
        self.collect_by_name("Grenade")
        self.assertTrue(self.can_reach_region("d1_canals_06"))

    def test_entanglement_needs_grenade(self) -> None:
        everything_but(self, "Grenade")
        self.assertTrue(self.can_reach_region("d2_prison_06"))
        self.assertTrue(self.can_reach_location("Entanglement: Part 1 Reached"))
        self.assertFalse(self.can_reach_region("d2_prison_07"))
        self.collect_by_name("Grenade")
        self.assertTrue(self.can_reach_region("d2_prison_07"))

    def test_nexus_needs_ranged(self) -> None:
        everything_but(self, "Pistol", ".357 Magnum", "SMG", "Pulse Rifle", "Shotgun",
                       "Crossbow", "Grenade", "RPG", GRAVITY_GUN)
        self.assertTrue(self.can_reach_region("d3_c17_10a"))
        self.assertFalse(self.can_reach_region("d3_c17_10b"))
        self.collect_by_name("Grenade")
        self.assertFalse(self.can_reach_region("d3_c17_10b"))
        self.collect_by_name("Pistol")
        self.assertTrue(self.can_reach_region("d3_c17_10b"))

    def test_nexus_gravity_gun_only(self) -> None:
        everything_but(self, "Pistol", ".357 Magnum", "SMG", "Pulse Rifle", "Shotgun",
                       "Crossbow", "Grenade", "RPG", GRAVITY_GUN)
        self.collect(self.get_item_by_name(GRAVITY_GUN))
        self.assertTrue(self.can_reach_region("d3_c17_10b"))

    def test_nexus_past_arrival_needs_grenade(self) -> None:
        everything_but(self, "Grenade")
        self.assertTrue(self.can_reach_location("Follow Freeman!: Part 3 Reached"))
        self.assertFalse(self.can_reach_location("Follow Freeman!: Health Charger 1 (Part 3)"))
        self.assertFalse(self.can_reach_region("d3_c17_11"))
        self.collect_by_name("Grenade")
        self.assertTrue(self.can_reach_location("Follow Freeman!: Health Charger 1 (Part 3)"))
        self.assertTrue(self.can_reach_region("d3_c17_11"))

    def test_nexus_pickup_needs_grenade(self) -> None:
        everything_but(self, "Grenade", "Highway 17 Unlock")
        self.assertFalse(self.can_reach_location("First RPG"))
        self.collect_by_name("Grenade")
        self.assertTrue(self.can_reach_location("First RPG"))

    def test_car_keys_dropped(self) -> None:
        everything_but(self, "Buggy Keys")
        self.assertTrue(self.can_reach_region("d2_coast_03"))
        self.assertTrue(self.can_reach_region("d2_coast_10"))

    def test_highway_17_gravity_gun_dropped(self) -> None:
        everything_but(self, GRAVITY_GUN)
        self.assertTrue(self.can_reach_region("d2_coast_01"))
        self.assertTrue(self.can_reach_region("d2_coast_09"))
        self.assertFalse(self.can_reach_region("d3_citadel_04"))

    def test_highway_17_explosives(self) -> None:
        everything_but(self, "Grenade", "RPG")
        self.assertTrue(self.can_reach_region("d1_town_01"))
        self.assertFalse(self.can_reach_region("d2_coast_01"))
        self.collect_by_name("Grenade")
        self.assertTrue(self.can_reach_region("d2_coast_01"))

    def test_sandtraps_gunship(self) -> None:
        everything_but(self, "RPG")
        self.assertTrue(self.can_reach_region("d2_coast_10"))
        self.assertFalse(self.can_reach_region("d2_coast_11"))

    def test_sandtraps_bugbait(self) -> None:
        everything_but(self, "Bugbait")
        self.assertTrue(self.can_reach_location("First Bugbait"))
        self.assertFalse(self.can_reach_region("d2_coast_12"))
        self.collect_by_name("Bugbait")
        self.assertTrue(self.can_reach_region("d2_coast_12"))

    def test_chopper_airboat_gun_or_rpg(self) -> None:
        everything_but(self, "Airboat Gun")
        self.assertTrue(self.can_reach_region("d1_canals_13"))
        self.remove(self.get_items_by_name("RPG"))
        self.assertFalse(self.can_reach_region("d1_canals_13"))


class TestVehicleKeysPerLevel(HalfLife2TestBase):
    options = {"vehicle_keys_per_level": True}

    def test_keys_per_chapter(self) -> None:
        names = {i.name for i in self.multiworld.itempool}
        self.assertFalse({"Airboat Keys", "Buggy Keys"} & names)
        self.assertTrue({"Route Kanal Boat Keys", "Water Hazard Boat Keys",
                         "Highway 17 Buggy Keys", "Sandtraps Buggy Keys"} <= names)

    def test_vehicle_keys(self) -> None:
        everything_but(self, "Water Hazard Boat Keys", "Highway 17 Buggy Keys",
                       "Route Kanal Boat Keys")
        self.assertFalse(self.can_reach_region("d1_canals_06"))
        self.assertTrue(self.can_reach_region("d2_coast_01"))
        self.assertFalse(self.can_reach_region("d2_coast_03"))
        self.assertTrue(self.can_reach_region("d1_canals_05"))
        self.assertFalse(self.can_reach_location("Route Kanal: Complete"))
        self.assertTrue(self.can_reach_region("d2_coast_10"))

    def test_car_keys_strict(self) -> None:
        everything_but(self, "Sandtraps Buggy Keys")
        self.assertTrue(self.can_reach_region("d2_coast_03"))
        self.assertFalse(self.can_reach_region("d2_coast_10"))

    def test_buggy_gun_needs_its_buggy(self) -> None:
        rule = gate_rule(self.world, {"any": ["sandtraps battery"]}, "d2_coast_09")
        state = CollectionState(self.multiworld)
        state.collect(self.get_item_by_name("Buggy Gun"), True)
        state.collect(self.get_item_by_name("Highway 17 Buggy Keys"), True)
        self.assertFalse(rule(state))
        state.collect(self.get_item_by_name("Sandtraps Buggy Keys"), True)
        self.assertTrue(rule(state))


class TestWeaponsPerLevel(HalfLife2TestBase):
    options = {"weapons_per_level": True}

    def test_pool(self) -> None:
        names = [i.name for i in self.multiworld.itempool]
        self.assertFalse({"Pistol", "SMG", "Shotgun", "RPG", "Bugbait"} & set(names))
        self.assertTrue({"Route Kanal SMG", "Sandtraps RPG", "Sandtraps Bugbait",
                         "Follow Freeman! RPG"} <= set(names))
        self.assertEqual(names.count(GRAVITY_GUN), 4)
        self.assertNotIn("Crowbar", names)

    def test_every_chapter_has_every_weapon(self) -> None:
        names = {i.name for i in self.multiworld.itempool}
        self.assertTrue({"Our Benefactors Pistol", "Our Benefactors Crossbow",
                         "Point Insertion Shotgun", "Dark Energy RPG"} <= names)

    def test_needs_chargesanity(self) -> None:
        self.world.options.chargesanity.value = 0
        with self.assertRaises(OptionError):
            self.world.generate_early()

    def test_ravenholm_needs_its_own_weapons(self) -> None:
        own = ["We Don't Go to Ravenholm... Shotgun", "We Don't Go to Ravenholm... .357 Magnum",
               "We Don't Go to Ravenholm... Pulse Rifle",
               "We Don't Go to Ravenholm... Crossbow"]
        everything_but(self, *own)
        self.assertFalse(self.can_reach_region("d1_town_01"))
        self.assertTrue(self.can_reach_region("d2_coast_01"))
        self.collect_by_name(own[0])
        self.assertTrue(self.can_reach_region("d1_town_01"))

    def test_sandtraps_gunship_needs_sandtraps_rpg(self) -> None:
        everything_but(self, "Sandtraps RPG")
        self.assertTrue(self.can_reach_region("d2_coast_10"))
        self.assertFalse(self.can_reach_region("d2_coast_11"))
        self.assertTrue(self.can_reach_region("d3_c17_11"))
        self.collect_by_name("Sandtraps RPG")
        self.assertTrue(self.can_reach_region("d2_coast_11"))

    def test_sandtraps_bugbait(self) -> None:
        everything_but(self, "Sandtraps Bugbait")
        self.assertTrue(self.can_reach_location("First Bugbait"))
        self.assertFalse(self.can_reach_region("d2_coast_12"))
        self.collect_by_name("Sandtraps Bugbait")
        self.assertTrue(self.can_reach_region("d2_coast_12"))

    def test_unused_weapon_not_progression(self) -> None:
        crossbow = self.get_item_by_name("Highway 17 Crossbow")
        self.assertFalse(crossbow.advancement)
        self.assertTrue(self.get_item_by_name("Highway 17 RPG").advancement)


class TestWeaponsPerLevelLoose(HalfLife2TestBase):
    options = {"weapons_per_level": True, "logic_difficulty": "loose"}

    def test_chopper_needs_water_hazards_rpg(self) -> None:
        everything_but(self, "Airboat Gun", "Water Hazard RPG")
        self.assertFalse(self.can_reach_region("d1_canals_13"))
        self.collect_by_name("Water Hazard RPG")
        self.assertTrue(self.can_reach_region("d1_canals_13"))


class TestProgressiveWeapons(HalfLife2TestBase):
    options = {"progressive_weapons": True}
    GUNS = ("SMG", "Pulse Rifle", "Shotgun", "Crossbow")

    def test_pool(self) -> None:
        names = [i.name for i in self.multiworld.itempool]
        for gun in self.GUNS:
            self.assertEqual(names.count(f"Progressive {gun}"), 2)
            self.assertNotIn(gun, names)
        for weapon in ("Pistol", ".357 Magnum", "Grenade", "RPG", "Bugbait"):
            self.assertEqual(names.count(weapon), 1)

    def test_first_copy_is_the_gun(self) -> None:
        everything_but(self, ".357 Magnum", *(f"Progressive {gun}" for gun in self.GUNS))
        self.assertFalse(self.can_reach_region("d1_town_01"))
        self.collect(self.get_items_by_name("Progressive Shotgun")[0])
        self.assertTrue(self.can_reach_region("d1_town_01"))

    def test_slot_data(self) -> None:
        slot_data = self.world.fill_slot_data()
        self.assertIs(slot_data["progressive_weapons"], True)
        self.assertIs(slot_data["weapons_per_level"], False)


class TestProgressiveWeaponsNoChargers(HalfLife2TestBase):
    """The fewest checks: the extra copies still fit."""
    options = {"progressive_weapons": True, "chargesanity": False,
               "vehicle_keys_per_level": True, "shuffle_hev_suit": True,
               "shuffle_flashlight": True, "melee_throw": True, "randomize_aux_power": True}

    def test_pool_matches_locations(self) -> None:
        unfilled = [l for l in self.multiworld.get_locations(self.player) if l.item is None]
        pool = [i for i in self.multiworld.itempool if i.player == self.player]
        self.assertEqual(len(unfilled), len(pool))


class TestProgressivePerLevelWeapons(HalfLife2TestBase):
    """Guns per chapter, one alt fire item each for every chapter."""
    options = {"progressive_weapons": True, "weapons_per_level": True}
    GUNS = TestProgressiveWeapons.GUNS

    def test_pool(self) -> None:
        names = [i.name for i in self.multiworld.itempool]
        for gun in self.GUNS:
            self.assertEqual(names.count(f"{gun} Alt Fire"), 1)
            self.assertEqual(names.count(f"Highway 17 {gun}"), 1)
            self.assertNotIn(f"Progressive {gun}", names)
            self.assertNotIn(gun, names)
        self.assertEqual(sum(name.endswith(" Alt Fire") for name in names), len(self.GUNS))

    def test_logic_never_needs_an_alt_fire(self) -> None:
        everything_but(self, *(f"{gun} Alt Fire" for gun in self.GUNS))
        for location in self.multiworld.get_locations(self.player):
            self.assertTrue(location.can_reach(self.multiworld.state), location.name)

    def test_slot_data(self) -> None:
        slot_data = self.world.fill_slot_data()
        self.assertIs(slot_data["progressive_weapons"], True)
        self.assertIs(slot_data["weapons_per_level"], True)


class TestEverythingPerLevel(HalfLife2TestBase):
    """The biggest pool."""
    options = {"weapons_per_level": True, "progressive_weapons": True,
               "vehicle_keys_per_level": True,
               "shuffle_hev_suit": True, "shuffle_flashlight": True,
               "melee_throw": True, "randomize_aux_power": True}

    def test_pool_matches_locations(self) -> None:
        unfilled = [l for l in self.multiworld.get_locations(self.player) if l.item is None]
        pool = [i for i in self.multiworld.itempool if i.player == self.player]
        self.assertEqual(len(unfilled), len(pool))


class TestEverythingShuffled(HalfLife2TestBase):
    options = {"shuffle_hev_suit": True, "shuffle_flashlight": True, "melee_throw": True}

    def test_citadel_needs_shuffled_suit(self) -> None:
        everything_but(self, "HEV Suit")
        self.assertTrue(self.can_reach_region("d3_citadel_03"))
        self.assertFalse(self.can_reach_region("d3_citadel_04"))
        self.assertFalse(self.can_reach_location("Our Benefactors: Complete"))
        self.collect_by_name("HEV Suit")
        self.assertTrue(self.can_reach_location("Our Benefactors: Complete"))

    def test_items_in_pool(self) -> None:
        pool = {i.name for i in self.multiworld.itempool}
        self.assertTrue({"HEV Suit", "Flashlight", "Melee Throw"} <= pool)
        self.assertIn("Point Insertion Unlock", pool | {
            unlock_item_for_chapter[self.world.starting_chapter]})


class TestBugbaitSummon(HalfLife2TestBase):
    options = {"bugbait_summon": True}

    def test_reaches_the_client(self) -> None:
        self.assertIs(self.world.fill_slot_data()["bugbait_summon"], True)


class TestNoChargers(HalfLife2TestBase):
    options = {"chargesanity": False}

    def test_no_charger_checks(self) -> None:
        names = {l.name for l in self.multiworld.get_locations(self.player)}
        self.assertFalse(any("Charger" in n for n in names))


class TestOneChapterRequired(HalfLife2TestBase):
    options = {"missions_required": 1}

    def test_seal(self) -> None:
        self.assertEqual(self.world.missions_required_by_campaign["hl2"], 1)


class TestNoTraps(HalfLife2TestBase):
    options = {"trap_percentage": 0}

    def test_no_traps(self) -> None:
        traps = [i for i in self.multiworld.itempool if i.classification & ItemClassification.trap]
        self.assertEqual(traps, [])


class TestMegaBotSwarmOffByDefault(HalfLife2TestBase):
    options = {"trap_percentage": 100}

    def test_no_mega_bot_swarm(self) -> None:
        names = [i.name for i in self.multiworld.itempool]
        self.assertNotIn("Mega Bot Swarm Trap", names)
        self.assertIn("Bot Swarm Trap", names)


class TestMegaBotSwarmWeighted(HalfLife2TestBase):
    options = {"trap_percentage": 100, "mega_bot_swarm_trap_weight": 100}

    def test_mega_bot_swarm_rolled(self) -> None:
        names = [i.name for i in self.multiworld.itempool]
        self.assertIn("Mega Bot Swarm Trap", names)


class TestAllTraps(HalfLife2TestBase):
    options = {"trap_percentage": 100}

    def test_filler_all_traps(self) -> None:
        filler = [i for i in self.multiworld.itempool if i.name in filler_items]
        traps = [i for i in self.multiworld.itempool if i.name in trap_items]
        self.assertEqual(filler, [])
        self.assertGreater(len(traps), 0)
        self.assertEqual(len(set(trap_items)), 12)


class TestAuxPowerOff(HalfLife2TestBase):
    def test_not_in_pool(self) -> None:
        self.assertNotIn(AUX_POWER, {i.name for i in self.multiworld.itempool})


class TestAuxPowerRandomized(HalfLife2TestBase):
    options = {"randomize_aux_power": True, "starting_aux_power": 1}

    def test_stages_split(self) -> None:
        pooled = [i for i in self.multiworld.itempool if i.name == AUX_POWER]
        started = [i for i in self.multiworld.precollected_items[self.player]
                   if i.name == AUX_POWER]
        self.assertEqual((len(pooled), len(started)), (3, 1))
        self.assertFalse(pooled[0].advancement)


class TestAuxPowerAllStarting(HalfLife2TestBase):
    options = {"randomize_aux_power": True, "starting_aux_power": 4}

    def test_none_in_pool(self) -> None:
        self.assertNotIn(AUX_POWER, {i.name for i in self.multiworld.itempool})


class TestTrackerRegen(HalfLife2TestBase):
    """Universal Tracker regenerates from slot data, with another YAML or
    none: the seed's options must win over the tracker's own."""
    options = {"logic_difficulty": "loose", "shuffle_hev_suit": True,
               "melee_throw": True, "weapons_per_level": True}

    def regen(self):
        from argparse import Namespace

        from BaseClasses import MultiWorld
        from worlds.AutoWorld import AutoWorldRegister, call_all

        world_type = AutoWorldRegister.world_types[self.game]
        multiworld = MultiWorld(1)
        multiworld.game[1] = self.game
        multiworld.player_name = {1: "Tester"}
        multiworld.set_seed(None)
        args = Namespace()
        for name, option in world_type.options_dataclass.type_hints.items():
            setattr(args, name, {1: option.from_any(option.default)})
        multiworld.set_options(args)
        multiworld.state = CollectionState(multiworld)
        multiworld.re_gen_passthrough = {self.game: self.world.fill_slot_data()}
        for step in ("generate_early", "create_regions", "create_items", "set_rules"):
            call_all(multiworld, step)
        return multiworld.worlds[1]

    def test_seed_options_win(self) -> None:
        tracker = self.regen()
        self.assertEqual(tracker.options.logic_difficulty.current_key, "loose")
        self.assertTrue(tracker.options.shuffle_hev_suit)
        self.assertTrue(tracker.options.melee_throw)
        self.assertTrue(tracker.options.weapons_per_level)
        self.assertEqual(tracker.starting_chapter, self.world.starting_chapter)
        def real(pool) -> list[str]:
            return sorted(i.name for i in pool if i.name not in filler_items + trap_items)

        self.assertEqual(real(tracker.multiworld.itempool), real(self.multiworld.itempool))
        # Loose: Ravenholm's firepower is not asked for.
        state = CollectionState(tracker.multiworld)
        for item in tracker.multiworld.itempool:
            if item.name not in ("Shotgun", ".357 Magnum", "Pulse Rifle", "Crossbow") \
                    and not item.name.endswith((" Shotgun", " .357 Magnum", " Pulse Rifle",
                                                " Crossbow")):
                state.collect(item, True)
        self.assertTrue(state.can_reach_region("d1_town_01", 1))


class TestTrackerRegenProgressive(TestTrackerRegen):
    options = {"progressive_weapons": True}

    def test_seed_options_win(self) -> None:
        tracker = self.regen()
        self.assertTrue(tracker.options.progressive_weapons)
        self.assertFalse(tracker.options.weapons_per_level)
        names = [i.name for i in tracker.multiworld.itempool]
        self.assertEqual(names.count("Progressive SMG"), 2)
        self.assertNotIn("SMG", names)


class TestTrackerRegenProgressivePerLevel(TestTrackerRegen):
    options = {"logic_difficulty": "loose", "shuffle_hev_suit": True, "melee_throw": True,
               "weapons_per_level": True, "progressive_weapons": True}
