# Adds a disc overlay to the port: disc sectors listed in mods/disc-overlay.txt (next to the game's exe)
# are read from mod files instead of the disc image. This is how mods such as the Japanese voices work
# without changing the player's disc image or rebuilding the game. Without that file nothing changes.
#
# mods/disc-overlay.txt, one range per line ('#' starts a comment):
#   <first sector> <sector count> "<file, relative to mods/>" [<byte offset in that file>]
# A mod can be switched by a game setting, so a launcher can turn it on and off without a build:
#   settings "<key=value file, relative to mods/>"   read once, before the lines that use it
#   [when <key>]    the ranges after it are skipped when that key is off, 0 or false
#   [always]        the ranges after it always apply again
# RECOMP_DISC_OVERLAY_TRACE=1 logs each read served from a mod file. Later lines win where ranges overlap. A file shorter than its range reads as zeros past its end.
import pathlib, sys

src = pathlib.Path(sys.argv[1])

HEADER = r'''#pragma once
// Recomp Cook: disc overlay for mods (added by the recipe's disc_overlay.py).
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <memory>
#include <mutex>
#include <sstream>
#include <string>
#include <vector>

#ifdef _WIN32
extern "C" __declspec(dllimport) unsigned long __stdcall GetModuleFileNameW(struct HINSTANCE__ *, wchar_t *, unsigned long);
#endif

namespace recomp_mods
{
    struct DiscOverlayRange
    {
        uint64_t first = 0, end = 0, offset = 0; // bytes on the disc, and where the range starts in the file
        std::filesystem::path file;
        std::unique_ptr<std::ifstream> stream;
        bool reported = false;
    };

    struct DiscOverlay
    {
        std::vector<DiscOverlayRange> ranges;
        std::mutex lock;
        bool trace = false; // RECOMP_DISC_OVERLAY_TRACE=1: log every read served from a mod file
    };

    inline std::filesystem::path utf8Path(const std::string &text)
    {
#if defined(__cpp_char8_t)
        return std::filesystem::path(std::u8string(text.begin(), text.end()));
#else
        return std::filesystem::u8path(text);
#endif
    }

    inline std::filesystem::path discOverlayList()
    {
        if (const char *custom = std::getenv("RECOMP_DISC_OVERLAY"))
            return utf8Path(custom);
#ifdef _WIN32
        wchar_t self[4096];
        const unsigned long length = GetModuleFileNameW(nullptr, self, 4096);
        if (length > 0 && length < 4096)
            return std::filesystem::path(std::wstring(self, length)).parent_path() / "mods" / "disc-overlay.txt";
#endif
        return std::filesystem::path("mods") / "disc-overlay.txt";
    }

    inline DiscOverlay &discOverlay()
    {
        static DiscOverlay *overlay = []
        {
            auto *loaded = new DiscOverlay;
            const auto list = discOverlayList();
            std::ifstream in(list);
            std::string line, when;
            std::vector<std::pair<std::string, std::string>> settings;
            size_t skipped = 0;
            auto trim = [](std::string s)
            {
                const auto a = s.find_first_not_of(" \t\r"), b = s.find_last_not_of(" \t\r");
                return a == std::string::npos ? std::string() : s.substr(a, b - a + 1);
            };
            auto isOff = [&](const std::string &key)
            {
                for (const auto &[k, v] : settings)
                    if (k == key)
                        return v == "off" || v == "0" || v == "false";
                return false; // not set: on
            };
            while (std::getline(in, line))
            {
                line = trim(line);
                if (line.empty() || line[0] == '#')
                    continue;
                if (line.rfind("settings ", 0) == 0)
                {
                    std::istringstream name(line.substr(9));
                    std::string file;
                    name >> std::quoted(file);
                    std::ifstream values(list.parent_path() / utf8Path(file));
                    std::string entry;
                    while (std::getline(values, entry))
                    {
                        const auto eq = entry.find('=');
                        if (eq != std::string::npos)
                            settings.emplace_back(trim(entry.substr(0, eq)), trim(entry.substr(eq + 1)));
                    }
                    continue;
                }
                if (line == "[always]")
                {
                    when.clear();
                    continue;
                }
                if (line.rfind("[when ", 0) == 0 && line.back() == ']')
                {
                    when = trim(line.substr(6, line.size() - 7));
                    continue;
                }
                if (!when.empty() && isOff(when))
                {
                    ++skipped;
                    continue;
                }
                std::istringstream fields(line);
                uint64_t sector = 0, count = 0, offset = 0;
                std::string file;
                if (!(fields >> sector >> count >> std::quoted(file)) || count == 0)
                {
                    std::fprintf(stderr, "[mods] disc overlay: can't read line: %s\n", line.c_str());
                    continue;
                }
                fields >> offset;
                DiscOverlayRange range;
                range.first = sector * 2048u;
                range.end = (sector + count) * 2048u;
                range.offset = offset;
                range.file = list.parent_path() / utf8Path(file);
                loaded->ranges.push_back(std::move(range));
            }
            loaded->trace = std::getenv("RECOMP_DISC_OVERLAY_TRACE") != nullptr;
            if (skipped)
                std::fprintf(stderr, "[mods] disc overlay: %zu ranges switched off by a setting\n", skipped);
            if (!loaded->ranges.empty())
                std::fprintf(stderr, "[mods] disc overlay: %zu ranges from %s\n", loaded->ranges.size(), reinterpret_cast<const char *>(list.u8string().c_str()));
            std::fflush(stderr);
            return loaded;
        }();
        return *overlay;
    }

    // Call after reading `bytes` bytes from disc sector `lbn` into `dst`.
    inline void applyDiscOverlay(uint32_t lbn, uint8_t *dst, size_t bytes)
    {
        auto &overlay = discOverlay();
        if (overlay.ranges.empty() || bytes == 0)
            return;
        const uint64_t start = uint64_t(lbn) * 2048u, end = start + bytes;
        std::lock_guard<std::mutex> guard(overlay.lock);
        for (auto &range : overlay.ranges)
        {
            const uint64_t from = std::max(start, range.first), to = std::min(end, range.end);
            if (from >= to)
                continue;
            uint8_t *out = dst + (from - start);
            std::memset(out, 0, size_t(to - from));
            if (!range.stream)
                range.stream = std::make_unique<std::ifstream>(range.file, std::ios::binary);
            if (!*range.stream)
            {
                if (!range.reported)
                    std::fprintf(stderr, "[mods] disc overlay: missing %s\n", reinterpret_cast<const char *>(range.file.u8string().c_str()));
                range.reported = true;
                range.stream->clear();
                continue;
            }
            range.stream->clear();
            range.stream->seekg(std::streamoff(range.offset + (from - range.first)));
            range.stream->read(reinterpret_cast<char *>(out), std::streamsize(to - from));
            range.stream->clear();
            if (overlay.trace)
                std::fprintf(stderr, "[mods] sector %u (+%u) from %s at %llu\n", unsigned(from / 2048u), unsigned((to - from + 2047u) / 2048u),
                             reinterpret_cast<const char *>(range.file.filename().u8string().c_str()), (unsigned long long)(range.offset + (from - range.first)));
        }
    }
}
'''


def patch(rel, old, new, include):
    p = src / rel
    t = p.read_text(encoding='utf-8')
    if 'recomp_mods::applyDiscOverlay' in t:
        return
    if t.count(old) != 1:
        sys.exit(f'disc_overlay.py: the port changed, {rel} no longer has the expected code')
    t = t.replace(old, new)
    t = f'#include "{include}"\n' + t
    p.write_text(t, encoding='utf-8')


runtime_dir = src / 'vendor/PS2Recomp/ps2xRuntime/src/lib/Kernel/Stubs/Helpers'
iop_dir = src / 'vendor/PS2Recomp/ps2xIOP/src/emulator/imports'
for d in (runtime_dir, iop_dir):
    (d / 'recomp_disc_overlay.h').write_text(HEADER, encoding='utf-8')

# The game's own reads (EE), from the disc image.
patch('vendor/PS2Recomp/ps2xRuntime/src/lib/Kernel/Stubs/Helpers/Support.h',
      '            return readHostRange(cdImage, offset, dst, byteCount);\n',
      '            const bool readOk = readHostRange(cdImage, offset, dst, byteCount);\n'
      '            if (readOk)\n'
      '                recomp_mods::applyDiscOverlay(lbn, dst, byteCount);\n'
      '            return readOk;\n',
      'recomp_disc_overlay.h')
# The sound processor's reads (IOP).
patch('vendor/PS2Recomp/ps2xIOP/src/emulator/imports/iop_cdvd.cpp',
      '            if (!read || !memory.writeRam(destination, bytes.data(), bytes.size()))\n',
      '            if (read)\n'
      '                recomp_mods::applyDiscOverlay(lsn, bytes.data(), bytes.size());\n'
      '            if (!read || !memory.writeRam(destination, bytes.data(), bytes.size()))\n',
      'recomp_disc_overlay.h')
# The port's own file lookup (sceCdSearchFile), which reads the disc's directory: a mod that replaces a file with a
# bigger one (the Japanese LINKDATA.ANS) also replaces its directory entry, so the game is told the new size.
(src / 'src/recomp_disc_overlay.h').write_text(HEADER, encoding='utf-8')
patch('src/native_cd.cpp',
      '    return bool(iso.read(reinterpret_cast<char *>(out), static_cast<std::streamsize>(length)));\n',
      '    const bool readOk = bool(iso.read(reinterpret_cast<char *>(out), static_cast<std::streamsize>(length)));\n'
      '    if (readOk && offset % sectorSize == 0)\n'
      '        recomp_mods::applyDiscOverlay(uint32_t(offset / sectorSize), out, length);\n'
      '    return readOk;\n',
      'recomp_disc_overlay.h')
print('Disc overlay for mods added')
