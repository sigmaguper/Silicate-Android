#!/usr/bin/env python3
"""Apply source-level compatibility fixes for Geode 6.1.0 / GD 2.2091."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1]).resolve()
src = root / "src"

def edit(rel, replacements):
    path = src / rel
    data = path.read_text(encoding="utf-8")
    original = data
    for old, new in replacements:
        if old not in data:
            raise SystemExit(f"Patch context not found in {rel}: {old[:100]!r}")
        data = data.replace(old, new)
    if data != original:
        path.write_text(data, encoding="utf-8")
        print(f"patched {rel}")

compat = src / "gd_compat.hpp"
compat.write_text("""#pragma once

#include <Geode/Geode.hpp>
#include <map>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>

// Legacy GD container names used by this source map to standard C++ types.
namespace gd = std;

namespace silicate::compat {
inline std::unordered_set<int>& ringRelatedSet(PlayerObject* player) {
    static std::unordered_map<PlayerObject*, std::unordered_set<int>> values;
    return values[player];
}

inline std::map<int, bool>& jumpPadRelated(PlayerObject* player) {
    static std::unordered_map<PlayerObject*, std::map<int, bool>> values;
    return values[player];
}
} // namespace silicate::compat
""", encoding="utf-8")

for rel in (
    "checkpoint/checkpoint.hpp",
    "physics/collisions.hpp",
    "hooks/GameObject.cpp",
    "hooks/GJBaseGameLayer.cpp",
):
    path = src / rel
    data = path.read_text(encoding="utf-8")
    marker = "#include <Geode/Geode.hpp>"
    if marker in data and '#include "../gd_compat.hpp"' not in data:
        data = data.replace(marker, marker + '\n#include "../gd_compat.hpp"', 1)
    elif '#include "../gd_compat.hpp"' not in data:
        data = '#include "../gd_compat.hpp"\n' + data
    path.write_text(data, encoding="utf-8")
    print(f"patched {rel} (gd compatibility include)")

edit("checkpoint/checkpoint.hpp", [
    ("gd::unordered_map<int, GJPointDouble> m_rotateObjectsRelated;",
     "decltype(PlayerObject::m_rotateObjectsRelated) m_rotateObjectsRelated;"),
    ("gd::unordered_map<int, GameObject*> m_maybeRotatedObjectsMap;",
     "decltype(PlayerObject::m_potentialSlopeMap) m_maybeRotatedObjectsMap;"),
    ("gd::unordered_set<int> m_ringRelatedSet;",
     "std::unordered_set<int> m_ringRelatedSet;"),
    ("gd::vector<cocos2d::CCObject*> m_touchingRings;",
     "std::vector<cocos2d::CCObject*> m_touchingRings;"),
    ("gd::unordered_set<int> m_touchedRings;",
     "decltype(PlayerObject::m_touchedRings) m_touchedRings;"),
    ("gd::vector<float> m_playerFollowFloats;",
     "decltype(PlayerObject::m_playerFollowFloats) m_playerFollowFloats;"),
    ("gd::map<int, bool> m_jumpPadRelated;",
     "std::map<int, bool> m_jumpPadRelated;"),
    ("gd::map<int, bool> m_holdingButtons;",
     "decltype(PlayerObject::m_holdingButtons) m_holdingButtons;"),
    ("gd::unordered_map<int, int> m_persistentItemMap;",
     "std::unordered_map<int, int> m_persistentItemMap;"),
])

edit("physics/collisions.cpp", [
    ('#include "collisions.hpp"',
     '#include "collisions.hpp"\n#include "../gd_compat.hpp"'),
    ("player->m_jumpPadRelated.contains(forceID)",
     "silicate::compat::jumpPadRelated(player).contains(forceID)"),
    ("player->m_jumpPadRelated.at(forceID)",
     "silicate::compat::jumpPadRelated(player).at(forceID)"),
    ("player->m_jumpPadRelated.insert({forceID, true})",
     "silicate::compat::jumpPadRelated(player).insert({forceID, true})"),
])

edit("physics/player.cpp", [
    ('#include "player.hpp"',
     '#include "player.hpp"\n#include "../gd_compat.hpp"'),
    ("player->m_ringRelatedSet.find(ring->m_uniqueID) != player->m_ringRelatedSet.end()",
     "silicate::compat::ringRelatedSet(player).contains(ring->m_uniqueID)"),
    ("player->m_ringRelatedSet.insert(ring->m_uniqueID)",
     "silicate::compat::ringRelatedSet(player).insert(ring->m_uniqueID)"),
])

edit("checkpoint/checkpoint.hpp", [
    ("    unsigned char m_stateNoStickX;\n", ""),
    ("    unsigned char m_stateNoStickY;\n", ""),
    ("    unsigned char m_stateUnk2;\n", ""),
])

edit("checkpoint/checkpoint.cpp", [
    ("    p->m_ringRelatedSet = m_ringRelatedSet;",
     "    silicate::compat::ringRelatedSet(p) = m_ringRelatedSet;"),
    ("    c.m_ringRelatedSet = p->m_ringRelatedSet;",
     "    c.m_ringRelatedSet = silicate::compat::ringRelatedSet(p);"),
    ("    p->m_jumpPadRelated = m_jumpPadRelated;",
     "    silicate::compat::jumpPadRelated(p) = m_jumpPadRelated;"),
    ("    c.m_jumpPadRelated = p->m_jumpPadRelated;",
     "    c.m_jumpPadRelated = silicate::compat::jumpPadRelated(p);"),
    ("    p->m_stateNoStickX = m_stateNoStickX;\n", ""),
    ("    p->m_stateNoStickY = m_stateNoStickY;\n", ""),
    ("    p->m_stateUnk2 = m_stateUnk2;\n", ""),
    ("    c.m_stateNoStickX = p->m_stateNoStickX;\n", ""),
    ("    c.m_stateNoStickY = p->m_stateNoStickY;\n", ""),
    ("    c.m_stateUnk2 = p->m_stateUnk2;\n", ""),
])

edit("trajectory/trajectory.cpp", [
    ("    pl->m_gameState.m_unkDouble3 += physicsDt / timeWarp;\n", ""),
])

edit("settings/settings.hpp", [
    ('std::filesystem::path settingsPath =\n        geode::Mod::get()->getConfigDir(true) / "settings.json";',
     'std::filesystem::path settingsPath(\n        (geode::Mod::get()->getConfigDir(true) / "settings.json").string());'),
    ('std::filesystem::path keybindsPath =\n        geode::Mod::get()->getConfigDir(true) / "keybinds.json";',
     'std::filesystem::path keybindsPath(\n        (geode::Mod::get()->getConfigDir(true) / "keybinds.json").string());'),
])

edit("bot/bot.cpp", [
    ("fs::path dir = Mod::get()->getPersistentDir(true);",
     "fs::path dir(Mod::get()->getPersistentDir(true).string());"),
    ('std::filesystem::path settingsPath =\n        geode::Mod::get()->getConfigDir(true) / "settings.json";',
     'std::filesystem::path settingsPath(\n        (geode::Mod::get()->getConfigDir(true) / "settings.json").string());'),
    ('std::filesystem::path keybindsPath =\n        geode::Mod::get()->getConfigDir(true) / "keybinds.json";',
     'std::filesystem::path keybindsPath(\n        (geode::Mod::get()->getConfigDir(true) / "keybinds.json").string());'),
    ('auto presetPath = Mod::get()->getPersistentDir() / "presets" /\n                          std::string(settings.lastLoadedPreset + ".json");',
     'std::filesystem::path presetPath(\n            (Mod::get()->getPersistentDir() / "presets" /\n             std::string(settings.lastLoadedPreset + ".json")).string());'),
])

edit("hooks/PauseLayer.cpp", [
    ("        CCSprite* sprite = CCSprite::create(\"silicate-button.png\"_spr);\n        sprite->setScale(0.35f);",
     "        CCSprite* sprite = CCSprite::create(\"silicate-button.png\"_spr);\n        if (!sprite) return;\n        sprite->setScale(0.35f);"),
    ("        CCNode* menu = this->getChildByID(\"right-button-menu\");\n        menu->addChild(btn);\n        menu->updateLayout();",
     "        if (!btn) return;\n        CCNode* menu = this->getChildByID(\"right-button-menu\");\n        if (!menu) {\n            auto winSize = CCDirector::sharedDirector()->getWinSize();\n            auto fallback = CCMenu::create();\n            if (!fallback) return;\n            fallback->setID(\"silicate-fallback-menu\");\n            fallback->setPosition({winSize.width - 28.f, winSize.height - 30.f});\n            this->addChild(fallback, 10);\n            menu = fallback;\n        }\n        menu->addChild(btn);\n        menu->updateLayout();"),
    ("#ifdef GEODE_IS_WINDOWS\n    void onSilicateOpen(CCObject*) { Bot::get()->ui().toggle(); }\n#else\n    void onSilicateOpen(CCObject*) {}\n#endif",
     "#ifdef GEODE_IS_WINDOWS\n    void onSilicateOpen(CCObject*) { Bot::get()->ui().toggle(); }\n#else\n    void onSilicateOpen(CCObject*) {\n        auto bot = Bot::get();\n        const bool enabled = bot->isEnabled();\n        createQuickPopup(\n            \"Silicate Android\",\n            enabled ? \"Silicate is enabled. Toggle it off?\" : \"Silicate is disabled. Enable it?\",\n            \"Cancel\", \"Toggle\",\n            [bot](FLAlertLayer*, bool confirmed) {\n                if (!confirmed) return;\n                bot->m_enabled->inner() = !bot->m_enabled->inner();\n                bot->m_enabled->notifyChange();\n            });\n    }\n#endif"),
])

edit("label/label.cpp", [
    ('auto labelConfigPath = Mod::get()->getConfigDir() / "labels.json";',
     'std::filesystem::path labelConfigPath(\n        (Mod::get()->getConfigDir() / "labels.json").string());'),
])

for rel in ("label/label.hpp", "label/label.cpp"):
    path = src / rel
    data = path.read_text(encoding="utf-8")
    data = re.sub(r"\bLabel\b", "SilicateLabel", data)
    path.write_text(data, encoding="utf-8")
    print(f"renamed local Label type in {rel}")

edit("replay/system.cpp", [
    ('return Mod::get()->getPersistentDir(true) / "replays" /\n           (m_replayName + ".slc");',
     'return std::filesystem::path(\n        (Mod::get()->getPersistentDir(true) / "replays" /\n         (m_replayName + ".slc")).string());'),
    ('const std::filesystem::path path =\n        Mod::get()->getPersistentDir(true) / "backups" /\n        fmt::format("_backup_{:%Y%m%d_%H%M%S}_{}.slc", timestamp, name);',
     'const std::filesystem::path path(\n        (Mod::get()->getPersistentDir(true) / "backups" /\n         fmt::format("_backup_{:%Y%m%d_%H%M%S}_{}.slc", timestamp, name)).string());'),
])

edit("ui/manager.cpp", [
    ('std::filesystem::directory_iterator(\n             Mod::get()->getPersistentDir() / "replays")',
     'std::filesystem::directory_iterator(\n             (Mod::get()->getPersistentDir() / "replays").string())'),
    ('std::filesystem::directory_iterator(\n             Mod::get()->getPersistentDir() / "presets")',
     'std::filesystem::directory_iterator(\n             (Mod::get()->getPersistentDir() / "presets").string())'),
    ('std::filesystem::directory_iterator(\n             Mod::get()->getPersistentDir() / "scripts")',
     'std::filesystem::directory_iterator(\n             (Mod::get()->getPersistentDir() / "scripts").string())'),
    ('auto path = Mod::get()->getPersistentDir() / "presets" /\n                                    (m_state.m_presetName + ".json");',
     'std::filesystem::path path(\n                            (Mod::get()->getPersistentDir() / "presets" /\n                             (m_state.m_presetName + ".json")).string());'),
])

edit("ui/hook.cpp", [
    ('std::filesystem::path dest =\n                Mod::get()->getPersistentDir() / "replays" / path.filename();',
     'std::filesystem::path dest(\n                (Mod::get()->getPersistentDir() / "replays" / path.filename()).string());'),
])

edit("hooks/PlayLayer.cpp", [
    ("        this->m_gameState.m_unkDouble3 = 0.0;\n", ""),
    ("    bool init(GJGameLevel* level, bool useReplay, bool dontCreateObjects) {",
     "    bool init(GJGameLevel* level, bool dontCreateObjects) {"),
    ("            return PlayLayer::init(level, useReplay, dontCreateObjects);",
     "            return PlayLayer::init(level, dontCreateObjects);"),
    ("        if (!PlayLayer::init(level, useReplay, dontCreateObjects)) {",
     "        if (!PlayLayer::init(level, dontCreateObjects)) {"),
    ('auto path = Mod::get()->getPersistentDir() / "replays" /\n                    (bot->ui().m_state.m_replayName + ".slc");',
     'std::filesystem::path path(\n            (Mod::get()->getPersistentDir() / "replays" /\n             (bot->ui().m_state.m_replayName + ".slc")).string());'),
    ('auto path = Mod::get()->getPersistentDir() / "replays" /\n                    ("replay.slc");',
     'std::filesystem::path path(\n            (Mod::get()->getPersistentDir() / "replays" /\n             "replay.slc").string());'),
])


# Silicate explicitly marks xDBot as incompatible upstream. Remove only that
# metadata entry so Geode allows both mods to be installed together.
import json
metadata = root / "mod.json"
if metadata.exists():
    mod_data = json.loads(metadata.read_text(encoding="utf-8"))
    incompatibilities = mod_data.get("incompatibilities", {})
    incompatibilities.pop("zilko.xdbot", None)
    if incompatibilities:
        mod_data["incompatibilities"] = incompatibilities
    else:
        mod_data.pop("incompatibilities", None)
    metadata.write_text(json.dumps(mod_data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("Removed xDBot incompatibility declaration.")

print("Geode 6.1.0 compatibility patches applied.")
