// What killed the player, in words.
#pragma once

#include <string>

class CBasePlayer;
class CTakeDamageInfo;

namespace ap {

// A phrase that completes "<player> died to ...": the client builds the
// DeathLink message that way, so every answer is a noun phrase.
std::string DeathCause(CBasePlayer* victim, const CTakeDamageInfo& info);

}  // namespace ap
