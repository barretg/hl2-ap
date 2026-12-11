// Bugbait Summon: with the seed's `bugbait_summon` on, squeezing bugbait
// (secondary fire) calls friendly antlions out of the ground on any map.
//
// They follow the player and fight what antlions fight, except the player's
// side: they and the player's allies leave each other alone. Friendliness is
// per antlion (its entity name, which saves), never the game's global
// `antlion_allied`, so a map's own antlions stay as hostile as they were.

#pragma once

class CBaseEntity;

namespace ap {

// How many summoned antlions can be up at once; a squeeze tops them up.
constexpr int kSummonedAntlions = 4;
// Between two squeezes that bring new ones. Any squeeze calls back those up.
constexpr float kSummonCooldownSeconds = 10.0f;

// LevelInitPostEntity, with the traps' classes and for the same reason.
void AntlionsPrecache();
void AntlionsLevelStart();

// hl2/weapon_bugbait.cpp SecondaryAttack, after the game's own squeeze.
void BugbaitSqueezed(CBaseEntity* owner);

// hl2/npc_antlion.cpp IsAllied: one of ours.
bool IsSummonedAntlion(CBaseEntity* entity);

// basecombatcharacter.cpp IRelationType: one is a summoned antlion and the
// other on the player's side.
bool AntlionTruce(CBaseEntity* a, CBaseEntity* b);

}  // namespace ap
