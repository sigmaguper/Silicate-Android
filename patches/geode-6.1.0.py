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
    ('#include <Geode/Geode.hpp>',
     '#include <Geode/Geode.hpp>\n#include <Geode/utils/async.hpp>\n#include <Geode/utils/file.hpp>\n#include <filesystem>'),
    ("        CCSprite* sprite = CCSprite::create(\"silicate-button.png\"_spr);\n        sprite->setScale(0.35f);",
     "        CCSprite* sprite = CCSprite::create(\"silicate-button.png\"_spr);\n        if (!sprite) return;\n        sprite->setScale(0.35f);"),
    ("        CCNode* menu = this->getChildByID(\"right-button-menu\");\n        menu->addChild(btn);\n        menu->updateLayout();",
     "        if (!btn) return;\n        CCNode* menu = this->getChildByID(\"right-button-menu\");\n        if (!menu) {\n            auto winSize = CCDirector::sharedDirector()->getWinSize();\n            auto fallback = CCMenu::create();\n            if (!fallback) return;\n            fallback->setID(\"silicate-fallback-menu\");\n            fallback->setPosition({winSize.width - 28.f, winSize.height - 30.f});\n            this->addChild(fallback, 10);\n            menu = fallback;\n        }\n        menu->addChild(btn);\n        menu->updateLayout();"),
    ("#ifdef GEODE_IS_WINDOWS\n    void onSilicateOpen(CCObject*) { Bot::get()->ui().toggle(); }\n#else\n    void onSilicateOpen(CCObject*) {\n        auto bot = Bot::get();\n        const bool enabled = bot->isEnabled();\n        createQuickPopup(\n            \"Silicate Android\",\n            enabled ? \"Silicate is enabled. Toggle it off?\" : \"Silicate is disabled. Enable it?\",\n            \"Cancel\", \"Toggle\",\n            [bot](FLAlertLayer*, bool confirmed) {\n                if (!confirmed) return;\n                bot->m_enabled->inner() = !bot->m_enabled->inner();\n                bot->m_enabled->notifyChange();\n            });\n    }\n#endif",
     "#ifdef GEODE_IS_WINDOWS\n    void onSilicateOpen(CCObject*) { Bot::get()->ui().toggle(); }\n#else\n    void onSilicateOpen(CCObject*) {\n        auto menu = this->getChildByID(\"silicate-actions-menu\");\n        if (menu) { menu->removeFromParentAndCleanup(true); return; }\n        auto record = CCMenuItemLabel::create(CCLabelBMFont::create(\"Record\", \"goldFont.fnt\"), this, menu_selector(SLPauseLayer::onSilicateRecord));\n        auto save = CCMenuItemLabel::create(CCLabelBMFont::create(\"Save\", \"goldFont.fnt\"), this, menu_selector(SLPauseLayer::onSilicateSave));\n        auto play = CCMenuItemLabel::create(CCLabelBMFont::create(\"Play\", \"goldFont.fnt\"), this, menu_selector(SLPauseLayer::onSilicatePlay));\n        auto import = CCMenuItemLabel::create(CCLabelBMFont::create(\"Import .slc\", \"goldFont.fnt\"), this, menu_selector(SLPauseLayer::onSilicateImport));\n        auto exportReplay = CCMenuItemLabel::create(CCLabelBMFont::create(\"Export .slc\", \"goldFont.fnt\"), this, menu_selector(SLPauseLayer::onSilicateExport));\n        if (!record || !save || !play || !import || !exportReplay) return;\n        auto actions = CCMenu::create(record, save, play, import, exportReplay, nullptr);\n        if (!actions) return;\n        actions->setID(\"silicate-actions-menu\");\n        actions->alignItemsVerticallyWithPadding(8.f);\n        auto size = CCDirector::sharedDirector()->getWinSize();\n        actions->setPosition({size.width * 0.5f, size.height * 0.5f});\n        this->addChild(actions, 100);\n    }\n\n    void onSilicateRecord(CCObject*) {\n        auto bot = Bot::get();\n        auto& rs = bot->replaySystem();\n        rs.m_actionAtom.clear();\n        rs.m_inputIndex = 0;\n        rs.m_replayName = \"android_recording\";\n        rs.m_startingSeed = rs.getCurrentRandomState();\n        bot->setMode(Bot::Mode::Recording);\n        FLAlertLayer::create(\"Silicate\", \"Recording started. Pause and press Save to write the .slc replay.\", \"OK\")->show();\n    }\n\n    void onSilicateSave(CCObject*) {\n        auto& rs = Bot::get()->replaySystem();\n        if (rs.m_actionAtom.m_actions.empty()) {\n            FLAlertLayer::create(\"Silicate\", \"There are no recorded inputs to save yet.\", \"OK\")->show();\n            return;\n        }\n        rs.save(rs.getCurrentPath());\n        FLAlertLayer::create(\"Silicate\", \"Replay saved in the Silicate/replays folder. Use Export .slc to choose a destination.\", \"OK\")->show();\n    }\n\n    void pickSilicateReplay(bool loadAfterImport) {\n        geode::utils::file::FilePickOptions options;\n        options.filters.push_back({\"Silicate replay\", {\"slc\"}});\n        auto bot = Bot::get();\n        geode::async::spawn(geode::utils::file::pick(geode::utils::file::PickMode::OpenFile, std::move(options)),\n            [bot, loadAfterImport](geode::utils::file::PickResult result) {\n                if (!result.isOk()) {\n                    FLAlertLayer::create(\"Silicate\", \"The file picker failed. Check the Geode log.\", \"OK\")->show();\n                    return;\n                }\n                auto selected = result.unwrap();\n                if (!selected) return;\n                std::filesystem::path source(selected->string());\n                if (source.extension() != \".slc\") {\n                    FLAlertLayer::create(\"Silicate\", \"Select a .slc replay file.\", \"OK\")->show();\n                    return;\n                }\n                auto dir = geode::Mod::get()->getPersistentDir(true) / \"replays\";\n                std::filesystem::create_directories(dir);\n                auto dest = dir / source.filename();\n                std::error_code ec;\n                std::filesystem::copy_file(source, dest, std::filesystem::copy_options::overwrite_existing, ec);\n                if (ec) {\n                    FLAlertLayer::create(\"Silicate\", fmt::format(\"Could not copy replay: {}\", ec.message()), \"OK\")->show();\n                    return;\n                }\n                if (loadAfterImport) {\n                    auto& rs = bot->replaySystem();\n                    rs.m_replayName = source.stem().string();\n                    rs.load(dest);\n                    FLAlertLayer::create(\"Silicate\", fmt::format(\"Imported and loaded {}\", source.filename().string()), \"OK\")->show();\n                } else {\n                    FLAlertLayer::create(\"Silicate\", fmt::format(\"Imported {} into Silicate/replays.\", source.filename().string()), \"OK\")->show();\n                }\n            });\n    }\n\n    void onSilicatePlay(CCObject*) { pickSilicateReplay(true); }\n    void onSilicateImport(CCObject*) { pickSilicateReplay(false); }\n\n    void onSilicateExport(CCObject*) {\n        auto& rs = Bot::get()->replaySystem();\n        if (rs.m_actionAtom.m_actions.empty()) {\n            FLAlertLayer::create(\"Silicate\", \"There is no replay to export. Record or load one first.\", \"OK\")->show();\n            return;\n        }\n        geode::utils::file::FilePickOptions options;\n        options.defaultPath = geode::utils::file::PickMode::SaveFile == geode::utils::file::PickMode::SaveFile\n            ? std::optional<asp::fs::Path>(asp::fs::Path((rs.m_replayName.empty() ? std::string(\"android_recording\") : rs.m_replayName) + \".slc\"))\n            : std::nullopt;\n        options.filters.push_back({\"Silicate replay\", {\"slc\"}});\n        geode::async::spawn(geode::utils::file::pick(geode::utils::file::PickMode::SaveFile, std::move(options)),\n            [bot = Bot::get()](geode::utils::file::PickResult result) {\n                if (!result.isOk()) return;\n                auto selected = result.unwrap();\n                if (!selected) return;\n                auto path = std::filesystem::path(selected->string());\n                if (path.extension() != \".slc\") path += \".slc\";\n                bot->replaySystem().save(path);\n                FLAlertLayer::create(\"Silicate\", fmt::format(\"Exported replay to {}\", path.filename().string()), \"OK\")->show();\n            });\n    }\n#endif"),
]);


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
