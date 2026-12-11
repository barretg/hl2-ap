#include "cbase.h"
#include "player.h"
#include "eventqueue.h"
#include "antlion_maker.h"
#include "npc_antlion.h"

#include <vector>

#include "ap_antlions.h"

#include "ap_state.h"
#include "ap_traps.h"

// memdbgon must be the last include file in a .cpp file!!!
#include "tier0/memdbgon.h"

namespace ap {
namespace {

const char* const kAntlionClass = "npc_antlion";
const char* const kSummonedName = "ap_summoned_antlion";

// HULL_MEDIUM, what an antlion surfaces with.
const Vector kAntlionMins(-16, -16, 0);
const Vector kAntlionMaxs(16, 16, 64);
const float kMinRadius = 96.0f;
const float kMaxRadius = 220.0f;
const float kSeparation = 56.0f;

// They surface one after another, the first once its AI has started up.
const float kFirstUnburrowSeconds = 0.3f;
const float kUnburrowStepSeconds = 0.25f;

float g_next_summon = 0.0f;

void Follow(CNPC_Antlion* antlion, CBasePlayer* player) {
    antlion->SetFollowTarget(player);
    antlion->SetMoveState(ANTLION_MOVE_FOLLOW);
}

// Calls back every summoned antlion still alive; how many there are.
int RecallSummoned(CBasePlayer* player) {
    int alive = 0;
    CBaseEntity* entity = nullptr;
    while ((entity = gEntList.FindEntityByName(entity, kSummonedName)) != nullptr) {
        auto* antlion = dynamic_cast<CNPC_Antlion*>(entity);
        if (antlion == nullptr || !antlion->IsAlive()) {
            continue;
        }
        Follow(antlion, player);
        ++alive;
    }
    return alive;
}

// One antlion under the floor at `at`, to dig itself out after `delay`.
bool SummonAt(CBasePlayer* player, const Vector& at, float delay) {
    auto* antlion = dynamic_cast<CNPC_Antlion*>(CreateEntityByName(kAntlionClass));
    if (antlion == nullptr) {
        return false;
    }
    // Named before Activate, which makes an allied antlion like the player.
    antlion->SetName(AllocPooledString(kSummonedName));
    antlion->KeyValue("startburrowed", "1");
    antlion->AddSpawnFlags(SF_NPC_FADE_CORPSE);
    antlion->SetAbsOrigin(at);
    antlion->SetAbsAngles(QAngle(0, RandomFloat(0.0f, 360.0f), 0));
    if (DispatchSpawn(antlion) < 0 || antlion->IsMarkedForDeletion()) {
        return false;
    }
    antlion->Activate();
    Follow(antlion, player);
    g_EventQueue.AddEvent(antlion, "Unburrow", delay, player, player);
    return true;
}

bool OnPlayersSide(CBaseEntity* entity) {
    switch (entity->Classify()) {
        case CLASS_PLAYER_ALLY:
        case CLASS_PLAYER_ALLY_VITAL:
        case CLASS_CITIZEN_PASSIVE:
        case CLASS_CITIZEN_REBEL:
        case CLASS_VORTIGAUNT:
        case CLASS_HACKED_ROLLERMINE:
            return true;
        default:
            return false;
    }
}

}  // namespace

void AntlionsPrecache() { UTIL_PrecacheOther(kAntlionClass); }

void AntlionsLevelStart() { g_next_summon = 0.0f; }

void BugbaitSqueezed(CBaseEntity* owner) {
    CBasePlayer* player = ToBasePlayer(owner);
    if (player == nullptr || !State().OptionBool("bugbait_summon", false)) {
        return;
    }
    const int alive = RecallSummoned(player);
    if (alive >= kSummonedAntlions || gpGlobals->curtime < g_next_summon) {
        return;
    }
    std::vector<Vector> placed;
    int made = 0;
    for (int i = alive; i < kSummonedAntlions; ++i) {
        Vector at;
        if (!FindSpawnSpot(player, kAntlionMins, kAntlionMaxs, kMinRadius, kMaxRadius, kSeparation,
                           placed, at)) {
            break;  // the whole search failed; the rest would too
        }
        if (UTIL_PointContents(at + Vector(0, 0, 16)) & MASK_WATER) {
            continue;  // it would only drown
        }
        if (SummonAt(player, at, kFirstUnburrowSeconds + kUnburrowStepSeconds * made)) {
            ++made;
        }
    }
    // Nowhere to surface costs nothing: the next squeeze tries again.
    if (made > 0) {
        g_next_summon = gpGlobals->curtime + kSummonCooldownSeconds;
    }
}

bool IsSummonedAntlion(CBaseEntity* entity) {
    return entity != nullptr && entity->Classify() == CLASS_ANTLION &&
           entity->NameMatches(kSummonedName);
}

bool AntlionTruce(CBaseEntity* a, CBaseEntity* b) {
    return (IsSummonedAntlion(a) && OnPlayersSide(b)) ||
           (IsSummonedAntlion(b) && OnPlayersSide(a));
}

}  // namespace ap
