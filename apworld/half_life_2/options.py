from __future__ import annotations

from dataclasses import dataclass

from Options import (
    Choice,
    DeathLink,
    DefaultOnToggle,
    PerGameCommonOptions,
    Range,
    StartInventoryPool,
    Toggle,
)

from .data import HALF_LIFE_2, MAX_MISSIONS_BY_CAMPAIGN


class MissionsRequired(Range):
    """How many chapters open Dark Energy.

    Dark Energy is never unlocked by an item: it opens once this many other
    chapters have been finished. The default is every one of them.
    """

    display_name = "Chapters Required"
    range_start = 1
    range_end = MAX_MISSIONS_BY_CAMPAIGN[HALF_LIFE_2]
    default = range_end


class LogicDifficulty(Choice):
    """How much help logic assumes you need to clear a chapter.

    strict: a chapter is only expected of you once you own what makes it
    reasonable: a firearm from Route Kanal, the Shotgun, .357 Magnum, Pulse
    Rifle or Crossbow for Ravenholm, an SMG, Pulse Rifle or Shotgun from
    Highway 17 on, the gravity gun for Ravenholm, Highway 17 and Sandtraps,
    the buggy keys for driving Highway 17 and
    Sandtraps, the Buggy Gun or the RPG for Sandtraps' battery, and the
    Airboat Gun for the hunter-chopper. The default.
    loose: those are dropped, and the buggy chapters may be expected on foot.
    What a chapter cannot be crossed without still applies at any difficulty:
    the boat keys, the gravity gun where the level needs it, the RPG where a
    gunship or strider bars the way, a Grenade or the RPG to flip Highway 17's
    buggy, the Airboat Gun or the RPG for the hunter-chopper, a ranged weapon
    for Water Hazard's explosive barrels, and a Grenade for Entanglement.
    """

    display_name = "Logic Difficulty"
    option_strict = 0
    option_loose = 1
    default = 0


class Chargesanity(DefaultOnToggle):
    """Every health charger and suit charger is a check, sent the moment you
    use one (an empty charger counts). Off, the seed is the map, chapter and
    pickup checks only."""

    display_name = "Chargesanity"


class ShuffleHevSuit(Toggle):
    """Shuffle the HEV suit into the item pool.

    Until it arrives you have no armour and no aux power. The HUD and weapon
    selection work regardless. When off, you have it from the start.
    """

    display_name = "Shuffle HEV Suit"


class AllowAuxWithoutHev(Toggle):
    """Aux power works before the HEV Suit arrives.

    Sprint, the flashlight's drain and extra air underwater all run on aux
    power, which normally needs the suit. With this on they do not; Randomize
    Aux Power still caps the meter. Only matters when the suit is shuffled.
    """

    display_name = "Allow Aux Without HEV"


class ShuffleFlashlight(Toggle):
    """Shuffle the flashlight into the item pool.

    Until the Flashlight arrives, the flashlight key does nothing. When off,
    you have it from the start, as in retail.
    """

    display_name = "Shuffle Flashlight"


class RandomizeAuxPower(Toggle):
    """Shuffle four Progressive Aux Power items into the pool.

    The aux meter (sprint, flashlight, extra air underwater) can only fill to
    a quarter per Progressive Aux Power held: none means no aux power at all,
    four is the full meter. When off, aux power works as in the base game.
    Never required by logic.
    """

    display_name = "Randomize Aux Power"


class StartingAuxPower(Range):
    """How many Progressive Aux Power items you start with when Randomize Aux
    Power is on. The rest are in the pool."""

    display_name = "Starting Aux Power"
    range_start = 0
    range_end = 4
    default = 0


class MeleeThrow(Toggle):
    """Add Melee Throw to the item pool.

    Once it arrives, secondary fire throws the crowbar. Walk over it to pick
    it back up. When off, there is no throw at all.
    """

    display_name = "Add Melee Throw"


class BugbaitSummon(Toggle):
    """Let bugbait summon friendly antlions on any map.

    Once you have the Bugbait, its secondary fire calls up to four antlions
    out of the ground. They follow you and fight your enemies, and leave your
    allies alone. Adds no item, and is never expected by logic. When off,
    squeezing bugbait does only what it does in Half-Life 2.
    """

    display_name = "Bugbait Summons Antlions"


class VehicleKeysPerLevel(Toggle):
    """Split the vehicle keys by chapter.

    When off, one Airboat Keys item drives the airboat in Route Kanal and
    Water Hazard, and one Buggy Keys item drives the buggy in Highway 17 and
    Sandtraps. When on, each of those chapters has its own keys (Route Kanal
    Boat Keys, Sandtraps Buggy Keys, and so on).
    """

    display_name = "Vehicle Keys Per Level"


class WeaponsPerLevel(Toggle):
    """Split the weapons by chapter.

    When off, a weapon's item lets you hold it everywhere. When on, a weapon
    is held only in chapters whose own item for it has arrived (Highway 17
    SMG, Follow Freeman! RPG). Every chapter has an item for every weapon.
    The Crowbar and the Progressive Gravity Gun stay one item. Needs
    Chargesanity: without the chargers there are too few checks.

    Can be combined with Progressive Weapons, which then adds one alt fire
    item per gun that works in every chapter.
    """

    display_name = "Weapons Per Level"


class ProgressiveWeapons(Toggle):
    """Make the alt fire of the SMG (grenade), Pulse Rifle (energy ball),
    Shotgun (double blast) and Crossbow (zoom) something you have to receive.
    Until then their secondary fire does nothing.

    With Weapons Per Level off, each of these guns comes as two items: the
    first Progressive SMG is the SMG without its grenade launcher, the second
    unlocks the launcher.

    With Weapons Per Level on, the guns are still one item per chapter
    (Highway 17 SMG), and each gun has one global alt fire item besides: SMG
    Alt Fire unlocks the grenade launcher in every chapter, but does not give
    you the SMG itself.

    Every other weapon is unaffected. Logic never expects an alt fire.
    """

    display_name = "Progressive Weapons"


class DeathLinkAmnesty(Range):
    """How many deaths are forgiven before one is sent to the multiworld.

    Only outgoing DeathLinks are affected: an incoming one always kills you.
    Each forgiven death says how much amnesty is left; once it runs out the
    next death goes out and the allowance starts again. Failing an objective
    (an escort lost, a fade to black) counts as a death. 0 sends every death.
    """

    display_name = "DeathLink Amnesty"
    range_start = 0
    range_end = 20
    default = 4


class ButterfingersReissue(DefaultOnToggle):
    """Whether the suit hands back a weapon the Butterfingers Trap knocked away.

    When on, it comes back after half a minute if you have not picked it up.

    When off, you have to go and get it. The suit only steps in once you have
    no weapons left at all. Moving to another map still returns it.
    """

    display_name = "Butterfingers Reissue"


class TrapPercentage(Range):
    """Percentage of your filler items replaced by traps.

    All are nuisances rather than punishments; none should cost you a run:

    - NPC Trap: four characters from the story (the G-Man, Kleiner, Eli and
      others) appear around you, each with a random mind of its own. Some
      follow you, some wander and talk.
    - Headcrab Trap: four headcrabs.
    - Butterfingers Trap: the weapon in your hands goes flying. The suit
      reissues it after half a minute if you cannot find it again (see
      Butterfingers Reissue). Any number can be out at once, each on its own
      clock.
    - Manhack Swarm Trap: four manhacks.
    - Bot Swarm Trap: six crowbar-wielding bots appear around you, in random
      bodies (citizens, Combine, vortigaunts, zombies), run about jumping over
      things, and swing at whatever they bump into, you included.
    - Mega Bot Swarm Trap: off unless Mega Bot Swarm Trap Weight is above 0
      (see Experimental).
    - Rollermine Trap: three rollermines roll out around you.
    - Bunny Hop Trap: you jump every time you land, for fifteen seconds.
    - Sticky Key Trap: one movement key (forward, back, or a strafe) is held
      down for fifteen seconds. You are told which.
    - Reload Trap: the weapon in your hands reloads from empty. The magazine
      goes back into your reserve first, so no ammo is lost.
    - Crow Trap: a dozen crows land around you.
    - Junk Trap: a shower of loose props falls on you from above. It barely
      hurts.
    """

    display_name = "Trap Percentage"
    range_start = 0
    range_end = 100
    default = 15


class MegaBotSwarmTrapWeight(Range):
    """Experimental. How often the Mega Bot Swarm Trap is picked when a trap
    is rolled, against a weight of 25 for every other trap. 0 leaves it out.

    The Mega Bot Swarm spawns one bot in every body the game has, about 73 at
    once on a full install, all with crowbars, all after you.

    Performance warning: that many bots at once can drop the frame rate
    badly, and the first time each body appears on a map it is loaded on the
    spot, which can stall the game for a moment. Leave this at 0 unless your
    machine copes.
    """

    display_name = "Mega Bot Swarm Trap Weight"
    range_start = 0
    range_end = 100
    default = 0


@dataclass
class HalfLife2Options(PerGameCommonOptions):
    missions_required: MissionsRequired
    logic_difficulty: LogicDifficulty
    chargesanity: Chargesanity
    shuffle_hev_suit: ShuffleHevSuit
    allow_aux_without_hev: AllowAuxWithoutHev
    shuffle_flashlight: ShuffleFlashlight
    randomize_aux_power: RandomizeAuxPower
    starting_aux_power: StartingAuxPower
    melee_throw: MeleeThrow
    bugbait_summon: BugbaitSummon
    vehicle_keys_per_level: VehicleKeysPerLevel
    weapons_per_level: WeaponsPerLevel
    progressive_weapons: ProgressiveWeapons
    trap_percentage: TrapPercentage
    butterfingers_reissue: ButterfingersReissue
    mega_bot_swarm_trap_weight: MegaBotSwarmTrapWeight
    start_inventory_from_pool: StartInventoryPool
    death_link: DeathLink
    death_link_amnesty: DeathLinkAmnesty
