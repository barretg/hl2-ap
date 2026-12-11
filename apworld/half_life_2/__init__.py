"""Archipelago world for Half-Life 2.

The campaign is cut into its own chapters. Each stays locked until its unlock
item arrives, and weapons must be received before they can be picked up. The
run opens with one chapter playable and is won by finishing Dark Energy, which
no item unlocks: it opens once `missions_required` other chapters are done.

Chapters are entered from a hub, so a warp loads the first map fresh and the
loadout is reapplied on spawn. Transitions inside a chapter are the game's own.
The structure is per game, so the episodes can join later as more campaigns.
"""

from __future__ import annotations

from typing import Any, ClassVar

from BaseClasses import Tutorial
from Options import DeathLink, OptionError, OptionGroup
from worlds.AutoWorld import WebWorld, World
from worlds.LauncherComponents import Component, Type, components, launch_subprocess

from .data import (
    ABILITY_ITEM_NAMES,
    AUX_POWER,
    CAMPAIGNS,
    CAMPAIGNS_BY_KEY,
    CHAPTERS,
    CHARGER_TRIGGER,
    HALF_LIFE_2,
    ITEMS,
    OPTIONAL_ITEM_NAMES,
    VICTORY,
    campaign_of,
)
from .items import (
    HalfLife2Item,
    copies,
    create_item,
    filler_items,
    filler_weights,
    item_name_groups,
    item_name_to_id,
    trap_items,
    per_level_weapons as per_level_weapon_names,
    progressive_weapon_for,
    trap_weights,
    universal_key_for,
    unlock_item_for_chapter,
    weapon_items,
)
from .locations import location_name_groups, location_name_to_id
from .options import (
    AllowAuxWithoutHev,
    BugbaitSummon,
    ButterfingersReissue,
    Chargesanity,
    DeathLinkAmnesty,
    HalfLife2Options,
    LogicDifficulty,
    MegaBotSwarmTrapWeight,
    MeleeThrow,
    MissionsRequired,
    RandomizeAuxPower,
    ShuffleFlashlight,
    ShuffleHevSuit,
    StartingAuxPower,
    TrapPercentage,
    VehicleKeysPerLevel,
    WeaponsPerLevel,
)
from .regions import create_regions
from .rules import chapter_is_startable

GAME_NAME = "Half-Life 2"


def launch_client(*args: str) -> None:
    from .client.launcher import launch

    launch_subprocess(launch, name="HalfLife2Client", args=args)


components.append(
    Component(
        "Half-Life 2 Client",
        func=launch_client,
        component_type=Type.CLIENT,
        game_name=GAME_NAME,
        supports_uri=True,
    )
)


class HalfLife2Web(WebWorld):
    theme = "dirt"
    tutorials = [
        Tutorial(
            "Multiworld Setup Guide",
            "A guide to setting up Half-Life 2 for Archipelago.",
            "English",
            "setup_en.md",
            "setup/en",
            ["hl2-ap"],
        )
    ]
    # In this order, ahead of Archipelago's own blocks; Experimental last.
    option_groups = [
        OptionGroup("Goal and Logic", [MissionsRequired, LogicDifficulty]),
        OptionGroup("Locations", [Chargesanity]),
        OptionGroup("Items", [VehicleKeysPerLevel, WeaponsPerLevel]),
        OptionGroup("Equipment", [ShuffleHevSuit, AllowAuxWithoutHev, ShuffleFlashlight,
                                  RandomizeAuxPower, StartingAuxPower]),
        OptionGroup("Gameplay", [MeleeThrow, BugbaitSummon]),
        OptionGroup("DeathLink", [DeathLink, DeathLinkAmnesty]),
        OptionGroup("Traps", [TrapPercentage, ButterfingersReissue]),
        OptionGroup("Experimental", [MegaBotSwarmTrapWeight]),
    ]


# Weighted by its own (experimental) option instead of the data.
MEGA_BOT_SWARM = "Mega Bot Swarm Trap"


class HalfLife2World(World):
    """Half-Life 2, with every chapter and every weapon locked behind
    Archipelago items."""

    game = GAME_NAME
    options_dataclass = HalfLife2Options
    options: HalfLife2Options
    web = HalfLife2Web()

    item_name_to_id = item_name_to_id
    location_name_to_id = location_name_to_id
    item_name_groups = item_name_groups
    location_name_groups = location_name_groups

    unlock_item_for_chapter: ClassVar[dict[str, str]] = unlock_item_for_chapter

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        # Options are assigned after construction; everything read from them
        # is filled in `generate_early`.
        # Items placed in this seed's pool.
        self.pool_item_names: set[str] = set()
        # Items the run opens with: the campaigns' starting items, plus
        # equipment left unshuffled.
        self.starting_items: list[str] = []
        self.starting_chapter: str = ""
        self.excluded_chapters: set[str] = set()
        self.excluded_triggers: set[str] = set()
        self.campaigns: list[str] = []
        self.missions_required_by_campaign: dict[str, int] = {}

    @property
    def obtainable_item_names(self) -> set[str]:
        """Every item this seed can ever hold. Gates naming anything else are
        not gates."""
        return self.pool_item_names | set(self.starting_items)

    @property
    def tracker_passthrough(self) -> dict[str, Any] | None:
        """The real seed's slot data when Universal Tracker re-generates: the
        starting chapter is rolled, so a local roll would disagree."""
        return getattr(self.multiworld, "re_gen_passthrough", {}).get(self.game)

    def interpret_slot_data(self, slot_data: dict[str, Any]) -> dict[str, Any]:
        """Universal Tracker's hook; returning the slot data asks it to
        generate again with it."""
        return slot_data

    def restore_options(self, slot_data: dict[str, Any]) -> None:
        """Universal Tracker may run with another YAML or none: every option
        the slot data carries is the seed's, logic difficulty and the item
        shuffles included."""
        for name in type(self.options).type_hints:
            if name in slot_data:
                option = getattr(self.options, name)
                setattr(self.options, name, type(option).from_any(slot_data[name]))
        # Older seeds' slot data lacks these: keys per chapter, weapons whole.
        if "vehicle_keys_per_level" not in slot_data:
            self.options.vehicle_keys_per_level.value = 1
        if "weapons_per_level" not in slot_data:
            self.options.weapons_per_level.value = WeaponsPerLevel.option_off
        # Sent as two flags, the first of them older than progressive weapons.
        if slot_data.get("progressive_weapons"):
            self.options.weapons_per_level.value = WeaponsPerLevel.option_progressive

    @property
    def included_chapters(self) -> list[dict[str, Any]]:
        """Every chapter this seed contains, finales included."""
        return [c for c in CHAPTERS if c["key"] not in self.excluded_chapters]

    def generate_early(self) -> None:
        passthrough = self.tracker_passthrough
        if passthrough:
            self.restore_options(passthrough)

        self.campaigns = [HALF_LIFE_2]
        if passthrough:
            self.campaigns = list(passthrough.get("campaigns", self.campaigns))

        self.excluded_chapters = {c["key"] for c in CHAPTERS if campaign_of(c) not in self.campaigns}
        weapons = self.options.weapons_per_level.value
        per_level_weapons = weapons == WeaponsPerLevel.option_on
        progressive_weapons = weapons == WeaponsPerLevel.option_progressive
        if per_level_weapons and not self.options.chargesanity and not passthrough:
            # Every chapter's item for every weapon outnumbers the checks
            # left without the chargers.
            raise OptionError(f"{self.player_name}: Weapons Per Level needs Chargesanity")
        if not self.options.chargesanity:
            self.excluded_triggers.add(CHARGER_TRIGGER)
        if passthrough:
            # The tracker may run without the YAML; the seed's sets are truth.
            self.excluded_chapters = set(passthrough.get("excluded_chapters", ())) | {
                c["key"] for c in CHAPTERS if campaign_of(c) not in self.campaigns
            }
            self.excluded_triggers = set(passthrough.get("excluded_triggers", ()))

        included = {c["key"] for c in self.included_chapters}
        included_maps = {m for c in self.included_chapters for m in c["maps"]}
        items_by_name = {entry["name"]: entry for entry in ITEMS}

        for key in self.campaigns:
            for name in CAMPAIGNS_BY_KEY[key].get("starting_items", ()):
                if name not in self.starting_items:
                    self.starting_items.append(name)

        per_level_keys = bool(self.options.vehicle_keys_per_level)
        pool = {name for name in weapon_items
                if campaign_of(items_by_name[name]) in self.campaigns
                and not (per_level_weapons and name in per_level_weapon_names)
                and not (progressive_weapons and name in progressive_weapon_for)}
        for name, option in OPTIONAL_ITEM_NAMES.items():
            if getattr(self.options, option):
                pool.add(name)
            else:
                self.starting_items.append(name)
        pool.update(name for name, option in ABILITY_ITEM_NAMES.items()
                    if getattr(self.options, option))
        if self.aux_power_in_pool():
            pool.add(AUX_POWER)
        for entry in ITEMS:
            group = entry.get("group")
            if group == "chapter" and entry["chapter"] in included:
                pool.add(entry["name"])
            elif group == "chapter_weapon" and per_level_weapons and entry["chapter"] in included:
                pool.add(entry["name"])
            elif (group == "progressive_weapon" and progressive_weapons
                  and campaign_of(entry) in self.campaigns):
                pool.add(entry["name"])
            elif group == "vehicle_key" and entry.get("chapter") in included:
                # A vehicle's one key is in the seed while any chapter it drives is.
                name = entry["name"]
                pool.add(name if per_level_keys else universal_key_for[name])
            elif group == "vehicle_upgrade" and set(entry.get("maps", ())) & included_maps:
                pool.add(entry["name"])
        self.pool_item_names = pool - set(self.starting_items)

        # Each finale's seal, clamped to the chapters this seed contains.
        wanted = {HALF_LIFE_2: self.options.missions_required.value}
        for key in self.campaigns:
            available = len([c for c in self.included_chapters
                             if not c["is_goal"] and campaign_of(c) == key])
            self.missions_required_by_campaign[key] = min(wanted.get(key, available), available)
        if passthrough:
            self.missions_required_by_campaign.update(
                passthrough.get("missions_required_by_campaign", {})
            )

        # The chapter open from the start has to be enterable with what the
        # run opens with, or sphere one is empty.
        chapters = [c for c in self.included_chapters if c["key"] in unlock_item_for_chapter]
        starting = None
        if passthrough:
            given = set(passthrough.get("starting_chapters", ()))
            starting = next((c for c in chapters if c["key"] in given), None)
        if starting is None:
            candidates = [c for c in chapters if chapter_is_startable(self, c)]
            starting = self.random.choice(candidates or chapters)
        self.starting_chapter = starting["key"]

        for name in self.starting_items:
            self.multiworld.push_precollected(self.create_item(name))
        if self.options.randomize_aux_power:
            for _ in range(self.options.starting_aux_power.value):
                self.multiworld.push_precollected(self.create_item(AUX_POWER))
        self.multiworld.push_precollected(
            self.create_item(unlock_item_for_chapter[self.starting_chapter])
        )

    def create_regions(self) -> None:
        create_regions(self)

    def create_item(self, name: str) -> HalfLife2Item:
        return create_item(self, name)

    def create_items(self) -> None:
        starting_unlock = unlock_item_for_chapter[self.starting_chapter]
        pool: list[HalfLife2Item] = []
        for name in sorted(self.pool_item_names):
            if name == starting_unlock:
                continue
            count = copies(name)
            if name == AUX_POWER:
                count -= self.options.starting_aux_power.value
            pool += [self.create_item(name) for _ in range(count)]
        remaining = len(self.multiworld.get_unfilled_locations(self.player)) - len(pool)
        if remaining < 0:
            raise AssertionError(f"{self.game}: {-remaining} more items than locations")
        pool += [self.create_item(name) for name in self.get_filler_names(remaining)]
        self.multiworld.itempool += pool

    def aux_power_in_pool(self) -> bool:
        """Whether any Progressive Aux Power is left to find after the starting copies."""
        return bool(self.options.randomize_aux_power) and (
            self.options.starting_aux_power.value < copies(AUX_POWER))

    def get_filler_names(self, count: int) -> list[str]:
        """Fill the leftover locations, with `trap_percentage` of them traps."""
        traps = round(count * self.options.trap_percentage.value / 100)
        weights = list(trap_weights)
        weights[trap_items.index(MEGA_BOT_SWARM)] = self.options.mega_bot_swarm_trap_weight.value
        names = self.random.choices(trap_items, weights=weights, k=traps)
        names += self.random.choices(filler_items, weights=filler_weights, k=count - traps)
        # Otherwise every trap lands in the same stretch of the pool.
        self.random.shuffle(names)
        return names

    def get_filler_item_name(self) -> str:
        return self.random.choices(filler_items, weights=filler_weights, k=1)[0]

    def set_rules(self) -> None:
        # Entrance and location rules are attached in `create_regions`.
        player = self.player
        finales = len(self.campaigns)
        self.multiworld.completion_condition[player] = (
            lambda state: state.has(VICTORY, player, finales)
        )

    def fill_slot_data(self) -> dict[str, Any]:
        """What the client needs to drive the game, and what Universal Tracker
        needs to rebuild the seed without the YAML."""
        return {
            "campaigns": list(self.campaigns),
            "goal_chapters": {key: CAMPAIGNS_BY_KEY[key]["goal_chapter"]
                              for key in self.campaigns},
            "missions_required_by_campaign": dict(self.missions_required_by_campaign),
            "starting_chapters": [self.starting_chapter],
            "excluded_chapters": sorted(self.excluded_chapters),
            "excluded_triggers": sorted(self.excluded_triggers),
            "starting_items": list(self.starting_items),
            "logic_difficulty": self.options.logic_difficulty.current_key,
            "shuffle_hev_suit": bool(self.options.shuffle_hev_suit),
            "shuffle_flashlight": bool(self.options.shuffle_flashlight),
            "melee_throw": bool(self.options.melee_throw),
            "bugbait_summon": bool(self.options.bugbait_summon),
            "vehicle_keys_per_level": bool(self.options.vehicle_keys_per_level),
            "weapons_per_level":
                self.options.weapons_per_level.value == WeaponsPerLevel.option_on,
            "progressive_weapons":
                self.options.weapons_per_level.value == WeaponsPerLevel.option_progressive,
            "butterfingers_reissue": bool(self.options.butterfingers_reissue),
            "randomize_aux_power": bool(self.options.randomize_aux_power),
            "starting_aux_power": self.options.starting_aux_power.value,
            "allow_aux_without_hev": bool(self.options.allow_aux_without_hev),
            "death_link": bool(self.options.death_link),
            "death_link_amnesty": self.options.death_link_amnesty.value,
        }
