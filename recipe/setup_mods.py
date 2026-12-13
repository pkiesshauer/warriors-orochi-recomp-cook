"""Give the port's setup program a Mods tab, and make it keep the settings it doesn't know.

WarriorsOrochi-Setup.exe rewrites orochi-settings.ini with only its own keys, so a mod's switch there
(japanese_voices, read by the disc overlay, see disc_overlay.py) was lost each time it saved. Now keys it
doesn't know are kept as they are, and each mod listed in mods/mods.txt (next to the game's exe) gets a
row on the Mods tab that switches it. The recipe writes that list on every build:

  # comment
  [japanese_voices]              the key in orochi-settings.ini: on or off
  name=Voices                    the row's name
  on=Japanese                    what the row shows when on (default "On")
  off=English                    ... and when off (default "Off")
  default=on                     when the ini doesn't have the key yet (must match the overlay: missing = on)
  about=...                      help text under the rows
  missing=...                    set when the mod isn't made: the row can't be switched and shows this as help

Runs after english.py (which rewrites setup_screen.cpp from git), on the files as they are.
usage: setup_mods.py <port folder>"""
import re, sys
from pathlib import Path

root = Path(sys.argv[1])
MARK = 'Recomp Cook: mods'


def patch(name, *swaps):
    path = root / 'src' / name
    text = path.read_text(encoding='utf8')
    assert MARK not in text, f'{name} is already patched'
    for old, new in swaps:
        if isinstance(old, re.Pattern):
            assert len(old.findall(text)) == 1, (name, old.pattern)
            text = old.sub(lambda m: new.replace('\\0', m.group(0)), text)
        else:
            assert text.count(old) == 1, (name, old)
            text = text.replace(old, new)
    path.write_bytes(text.encode('utf8'))


# ---- orochi_settings: keep unknown keys ----
patch('orochi_settings.h',
      ('#include <array>\n',
       '#include <array>\n#include <utility> // ' + MARK + '\n'),
      ('    std::string disc; // full path, in UTF-8; empty until one is chosen\n',
       '    std::string disc; // full path, in UTF-8; empty until one is chosen\n'
       '    // ' + MARK + ': keys this program doesn\'t know (a mod\'s switch, for one), kept as they are.\n'
       '    std::vector<std::pair<std::string, std::string>> other;\n'
       '    std::string otherValue(const std::string &key, const std::string &fallback) const\n'
       '    {\n'
       '        for (const auto &item : other)\n'
       '            if (item.first == key)\n'
       '                return item.second;\n'
       '        return fallback;\n'
       '    }\n'
       '    void setOther(const std::string &key, const std::string &value)\n'
       '    {\n'
       '        for (auto &item : other)\n'
       '            if (item.first == key)\n'
       '            {\n'
       '                item.second = value;\n'
       '                return;\n'
       '            }\n'
       '        other.emplace_back(key, value);\n'
       '    }\n'))

patch('orochi_settings.cpp',
      ('        else if (key == "mouse_buttons")\n            settings.mouseButtons = value != "off";\n',
       '        else if (key == "mouse_buttons")\n            settings.mouseButtons = value != "off";\n'
       '        // ' + MARK + ': any other key is kept (not a relative disc path, nor the old deinterlace key).\n'
       '        else if (key != "disc" && key != "deinterlace" && !key.empty())\n'
       '            settings.setOther(key, value);\n'),
      ('         << "disc=" << settings.disc << \'\\n\';\n',
       '         << "disc=" << settings.disc << \'\\n\';\n'
       '    for (const auto &item : settings.other) // ' + MARK + '\n'
       '        file << item.first << \'=\' << item.second << \'\\n\';\n'))

# ---- setup_screen: the Mods tab ----
MODS = r'''
    // ---- ''' + MARK + r''' (setup_mods.py): the Mods tab, from mods/mods.txt ----
    struct SetupMod
    {
        std::string key, name, on = "On", off = "Off", about, missing;
        bool byDefault = true;
    };
    std::vector<SetupMod> g_mods;
    constexpr int kSetupMaxMods = 8;

    void loadMods()
    {
        std::ifstream file(orochiProgramFolder() / "mods" / "mods.txt");
        std::string line;
        while (std::getline(file, line))
        {
            if (!line.empty() && line.back() == '\r')
                line.pop_back();
            if (line.empty() || line[0] == '#')
                continue;
            if (line.front() == '[' && line.back() == ']')
            {
                if (static_cast<int>(g_mods.size()) == kSetupMaxMods)
                    break;
                g_mods.push_back({});
                g_mods.back().key = line.substr(1, line.size() - 2);
                g_mods.back().name = g_mods.back().key;
                continue;
            }
            const size_t equals = line.find('=');
            if (g_mods.empty() || equals == std::string::npos)
                continue;
            SetupMod &mod = g_mods.back();
            const std::string key = line.substr(0, equals), value = line.substr(equals + 1);
            if (key == "name")
                mod.name = value;
            else if (key == "on")
                mod.on = value;
            else if (key == "off")
                mod.off = value;
            else if (key == "about")
                mod.about = value;
            else if (key == "missing")
                mod.missing = value;
            else if (key == "default")
                mod.byDefault = value != "off";
        }
    }

    int modIndex(Row row)
    {
        const int index = static_cast<int>(row) - static_cast<int>(Row::Mod0);
        return index >= 0 && index < kSetupMaxMods ? index : -1;
    }
    bool isMod(Row row) { return modIndex(row) >= 0; }
    bool modShown(Row row) { return !isMod(row) || modIndex(row) < static_cast<int>(g_mods.size()); }
    const SetupMod &modOf(Row row) { return g_mods[static_cast<size_t>(modIndex(row))]; }
    bool modOn(const OrochiSettings &settings, const SetupMod &mod)
    {
        return settings.otherValue(mod.key, mod.byDefault ? "on" : "off") != "off";
    }
    const char *kModsTabHelp =
        "Mods change the game without changing your disc image. Recomp Cook makes them from your own discs; "
        "switching one here takes effect the next time the game starts.";

'''

patch('setup_screen.cpp',
      # the tab
      ('        Cheats,\n        Count,\n    };\n',
       '        Cheats,\n        Mods, // ' + MARK + '\n        Count,\n    };\n'),
      (re.compile(r'        case Tab::Cheats: return [^\n]*\n'),
       '\\0        case Tab::Mods: return "Mods";\n'),
      # its rows: one per mod in mods.txt, up to kSetupMaxMods
      ('        KeyboardKeys,\n        Play,\n',
       '        KeyboardKeys,\n'
       '        Mod0, Mod1, Mod2, Mod3, Mod4, Mod5, Mod6, Mod7, // ' + MARK + '\n'
       '        Play,\n'),
      ('            return Tab::Controls;\n        default:\n            return Tab::Count;\n',
       '            return Tab::Controls;\n'
       '        case Row::Mod0: case Row::Mod1: case Row::Mod2: case Row::Mod3:\n'
       '        case Row::Mod4: case Row::Mod5: case Row::Mod6: case Row::Mod7:\n'
       '            return Tab::Mods;\n'
       '        default:\n            return Tab::Count;\n'),
      ('    enum class Outcome\n', MODS + '    enum class Outcome\n'),
      ('                if (tabOf(row) == m_tab || isButton(row))\n',
       '                if ((tabOf(row) == m_tab && modShown(row)) || isButton(row))\n'),
      ('        static const char *label(Row row)\n        {\n',
       '        static const char *label(Row row)\n        {\n'
       '            if (isMod(row))\n                return modOf(row).name.c_str();\n'),
      ('        std::string value(Row row) const\n        {\n',
       '        std::string value(Row row) const\n        {\n'
       '            if (isMod(row))\n'
       '            {\n'
       '                const SetupMod &mod = modOf(row);\n'
       '                return mod.missing.empty() ? (modOn(m_settings, mod) ? mod.on : mod.off) : "Not made";\n'
       '            }\n'),
      ('        static const char *help(Row row)\n        {\n',
       '        static const char *help(Row row)\n        {\n'
       '            if (isMod(row))\n'
       '            {\n'
       '                const SetupMod &mod = modOf(row);\n'
       '                return !mod.missing.empty() ? mod.missing.c_str() : !mod.about.empty() ? mod.about.c_str() : kModsTabHelp;\n'
       '            }\n'),
      ('        void change(Row row, int direction)\n        {\n            if (!enabled(row))\n                return;\n',
       '        void change(Row row, int direction)\n        {\n            if (!enabled(row))\n                return;\n'
       '            if (isMod(row))\n'
       '            {\n'
       '                const SetupMod &mod = modOf(row);\n'
       '                if (mod.missing.empty())\n'
       '                    m_settings.setOther(mod.key, modOn(m_settings, mod) ? "off" : "on");\n'
       '                return;\n'
       '            }\n'),
      # a tab without mods says so; on the buttons, the tab's help
      ('            if (m_tab == Tab::Controls)\n                drawConnectedControllersList(k);\n',
       '            if (m_tab == Tab::Controls)\n                drawConnectedControllersList(k);\n'
       '            if (m_tab == Tab::Mods && g_mods.empty())\n'
       '                wrapped(m_fonts.text, "No mods are set up for this game folder.", k * 76, k * kRowsTop, k * 800, k * 24, dim);\n'),
      ('                                    : help(m_focus);\n',
       '                                    : m_tab == Tab::Mods && isButton(m_focus) ? kModsTabHelp\n'
       '                                    : help(m_focus);\n'),
      ('    Settings settings = orochiLoadSettings();\n',
       '    Settings settings = orochiLoadSettings();\n    loadMods(); // ' + MARK + '\n'))
print('Setup: Mods tab added; unknown settings are kept')
