// What killed the player, in words. See ap_death.h.

#include "cbase.h"
#include "player.h"

#include "ap_death.h"

#include <cstring>

// memdbgon must be the last include file in a .cpp file!!!
#include "tier0/memdbgon.h"

namespace ap {
namespace {

struct Name {
    const char* classname;
    const char* phrase;
};

// Things that kill in their own right.
const Name kKillers[] = {
    {"ap_bot", "a crowbar-wielding bot"},
    {"combine_mine", "a hopper mine"},
    {"env_headcrabcanister", "a headcrab canister"},
    {"npc_alyx", "Alyx Vance"},
    {"npc_antlion", "an antlion"},
    {"npc_antlionguard", "an antlion guard"},
    {"npc_apcdriver", "a Combine APC"},
    {"npc_barnacle", "a barnacle"},
    {"npc_barney", "Barney Calhoun"},
    {"npc_breen", "Dr. Breen"},
    {"npc_citizen", "a citizen"},
    {"npc_clawscanner", "a shield scanner"},
    {"npc_combine_camera", "a Combine camera"},
    {"npc_combinedropship", "a Combine dropship"},
    {"npc_combinegunship", "a Combine gunship"},
    {"npc_crow", "a crow"},
    {"npc_cscanner", "a city scanner"},
    {"npc_dog", "Dog"},
    {"npc_eli", "Eli Vance"},
    {"npc_fastzombie", "a fast zombie"},
    {"npc_fastzombie_torso", "half a fast zombie"},
    {"npc_gman", "the G-Man"},
    {"npc_headcrab", "a headcrab"},
    {"npc_headcrab_black", "a poison headcrab"},
    {"npc_headcrab_fast", "a fast headcrab"},
    {"npc_headcrab_poison", "a poison headcrab"},
    {"npc_helicopter", "a Hunter-Chopper"},
    {"npc_kleiner", "Dr. Kleiner"},
    {"npc_manhack", "a manhack"},
    {"npc_metropolice", "a Civil Protection officer"},
    {"npc_monk", "Father Grigori"},
    {"npc_mossman", "Dr. Mossman"},
    {"npc_poisonzombie", "a poison zombie"},
    {"npc_rollermine", "a rollermine"},
    {"npc_sniper", "a Combine sniper"},
    {"npc_stalker", "a stalker"},
    {"npc_strider", "a strider"},
    {"npc_turret_ceiling", "a ceiling turret"},
    {"npc_turret_floor", "a Combine turret"},
    {"npc_turret_ground", "a ground turret"},
    {"npc_vortigaunt", "a vortigaunt"},
    {"npc_zombie", "a zombie"},
    {"npc_zombie_torso", "half a zombie"},
    {"prop_dropship_container", "a Combine dropship"},
    {"prop_vehicle_apc", "a Combine APC"},
    {"proto_sniper", "a Combine sniper"},
};

// Things someone else sends. `phrase` has no article: it follows an owner
// ("a Combine soldier's grenade", "their own grenade") or stands alone.
struct Weapon {
    const char* classname;
    const char* alone;
    const char* phrase;
};
const Weapon kWeapons[] = {
    {"apc_missile", "a rocket", "rocket"},
    {"crossbow_bolt", "a crossbow bolt", "crossbow bolt"},
    {"grenade_ar2", "an SMG grenade", "SMG grenade"},
    {"grenade_helicopter", "a helicopter bomb", "bomb"},
    {"mortarshell", "a mortar strike", "mortar strike"},
    {"npc_grenade_frag", "a grenade", "grenade"},
    {"prop_combine_ball", "an energy ball", "energy ball"},
    {"rpg_missile", "a rocket", "rocket"},
};

bool StartsWith(const char* text, const char* prefix) {
    return std::strncmp(text, prefix, std::strlen(prefix)) == 0;
}

bool ModelHas(CBaseEntity* entity, const char* part) {
    const char* model = STRING(entity->GetModelName());
    return model != nullptr && Q_stristr(model, part) != nullptr;
}

// Empty for an entity with no name of its own (the world, a trigger, a prop).
std::string KillerName(CBaseEntity* entity) {
    if (entity == nullptr) {
        return "";
    }
    const char* classname = entity->GetClassname();
    if (FStrEq(classname, "npc_combine_s")) {
        return ModelHas(entity, "super_soldier") ? "an Overwatch Elite" : "a Combine soldier";
    }
    for (const Name& known : kKillers) {
        if (FStrEq(classname, known.classname)) {
            return known.phrase;
        }
    }
    return StartsWith(classname, "func_tank") ? "a mounted gun" : "";
}

std::string ByDamageType(int type, bool prop, bool trigger) {
    if (type & (DMG_BLAST | DMG_BLAST_SURFACE)) {
        return "an explosion";
    }
    if (type & (DMG_BURN | DMG_SLOWBURN)) {
        return "fire";
    }
    if (type & DMG_SHOCK) {
        return "electrocution";
    }
    if (type & (DMG_RADIATION | DMG_ACID | DMG_NERVEGAS)) {
        return "toxic waste";
    }
    if (type & (DMG_POISON | DMG_PARALYZE)) {
        return "poison";
    }
    if (type & DMG_DISSOLVE) {
        return "disintegration";
    }
    if (type & (DMG_ENERGYBEAM | DMG_PLASMA)) {
        return "an energy beam";
    }
    if (type & (DMG_BULLET | DMG_BUCKSHOT | DMG_AIRBOAT)) {
        return "gunfire";
    }
    if (type & (DMG_CRUSH | DMG_PHYSGUN)) {
        return prop ? "a flying object" : "being crushed";
    }
    if (type & DMG_SLASH) {
        return "something sharp";
    }
    if (type & DMG_CLUB) {
        return "blunt force";
    }
    return trigger ? "a deadly hazard" : "unknown causes";
}

}  // namespace

std::string DeathCause(CBasePlayer* victim, const CTakeDamageInfo& info) {
    CBaseEntity* attacker = info.GetAttacker();
    CBaseEntity* inflictor = info.GetInflictor();
    const int type = info.GetDamageType();
    const bool own = attacker != nullptr && attacker == victim;

    if (own && inflictor == attacker) {
        // CommitSuicide (`kill`, `explode`) deals no damage, only death.
        if (info.GetDamage() <= 0.0f && (type & DMG_PREVENT_PHYSICS_FORCE)) {
            return "their own hand";
        }
        // trigger_waterydeath has its victim deal the leeches' damage.
        if (type == DMG_GENERIC) {
            return "leeches";
        }
    }
    if (type & DMG_FALL) {
        return "a long fall";
    }
    if (type & DMG_DROWN) {
        return "drowning";
    }

    const std::string killer = own ? "" : KillerName(attacker);
    if (inflictor != nullptr) {
        for (const Weapon& weapon : kWeapons) {
            if (!FStrEq(inflictor->GetClassname(), weapon.classname)) {
                continue;
            }
            if (own) {
                return std::string("their own ") + weapon.phrase;
            }
            return killer.empty() ? weapon.alone : killer + "'s " + weapon.phrase;
        }
    }
    // Before the attacker: a barrel the player or a soldier shot is still a barrel.
    const bool prop = inflictor != nullptr && StartsWith(inflictor->GetClassname(), "prop_physics");
    if (prop && (type & DMG_BLAST)) {
        return ModelHas(inflictor, "oildrum") ? "an explosive barrel" : "an explosion";
    }
    if (!killer.empty()) {
        return killer;
    }
    const std::string source = KillerName(inflictor);
    if (!source.empty()) {
        return source;
    }
    // The missile itself is the attacker when it has lost its owner.
    if (attacker != nullptr) {
        for (const Weapon& weapon : kWeapons) {
            if (FStrEq(attacker->GetClassname(), weapon.classname)) {
                return weapon.alone;
            }
        }
    }
    if ((type & DMG_VEHICLE) || (victim->IsInAVehicle() && (type & DMG_CRUSH))) {
        return victim->IsInAVehicle() ? "a vehicle crash" : "a moving vehicle";
    }
    // Rockets and thrown mines go off through an env_explosion we own.
    if (own && (type & DMG_BLAST)) {
        return "their own explosives";
    }
    const bool trigger = inflictor != nullptr && (FClassnameIs(inflictor, "trigger_hurt") ||
                                                  FClassnameIs(inflictor, "point_hurt"));
    return ByDamageType(type, prop, trigger);
}

}  // namespace ap
