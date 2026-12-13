"""Build all of PCSX2's Windows renderers into the port, and let the player choose one.

The port compiles PCSX2's GS with Direct3D 11 only (and its software renderer, which nothing selects). This adds
Direct3D 12, Vulkan and OpenGL from the same PCSX2 source, and the choice to the game and the setup program:
  orochi-settings.ini  pcsx2_api=dx11|dx12|vulkan|opengl|sw   (with renderer=pcsx2; renderer=own is the built-in one)
  game                 OROCHI_PCSX2_API, read where the GS starts (pcsx2_gs_bridge.cpp); falls back to Direct3D 11
                       when the chosen one can't start (no Vulkan driver, for one)
  setup program        the Renderer row lists them all
Direct3D 12 needs DirectX-Headers and Vulkan needs shaderc_shared.dll at run time; build.sh gets both from
gfx_deps.py and passes the headers' folder as OROCHI_DXHEADERS.
Runs after english.py and setup_mods.py, on the files as they are.
usage: renderers.py <port folder>"""
import re, sys
from pathlib import Path

root = Path(sys.argv[1])
MARK = 'Recomp Cook: renderers'


def patch(name, *swaps):
    path = root / name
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


# ---- the GS library: Direct3D 12, Vulkan and OpenGL beside Direct3D 11 ----
patch('config/pcsx2_gs.cmake',
      ('        ${gs}/Renderers/DX11/GSDevice11.cpp ${gs}/Renderers/DX11/GSTexture11.cpp)\n',
       '        ${gs}/Renderers/DX11/GSDevice11.cpp ${gs}/Renderers/DX11/GSTexture11.cpp\n'
       '        # ' + MARK + ' (renderers.py): Direct3D 12, Vulkan and OpenGL\n'
       '        ${gs}/Renderers/DX12/D3D12Builders.cpp ${gs}/Renderers/DX12/D3D12DescriptorHeapManager.cpp\n'
       '        ${gs}/Renderers/DX12/D3D12ShaderCache.cpp ${gs}/Renderers/DX12/D3D12StreamBuffer.cpp\n'
       '        ${gs}/Renderers/DX12/GSDevice12.cpp ${gs}/Renderers/DX12/GSTexture12.cpp\n'
       '        ${PCSX2_3RD}/d3d12memalloc/src/D3D12MemAlloc.cpp\n'
       '        ${gs}/Renderers/Vulkan/GSDeviceVK.cpp ${gs}/Renderers/Vulkan/GSTextureVK.cpp\n'
       '        ${gs}/Renderers/Vulkan/vk_mem_alloc.cpp ${gs}/Renderers/Vulkan/VKBuilders.cpp\n'
       '        ${gs}/Renderers/Vulkan/VKLoader.cpp ${gs}/Renderers/Vulkan/VKShaderCache.cpp\n'
       '        ${gs}/Renderers/Vulkan/VKStreamBuffer.cpp ${gs}/Renderers/Vulkan/VKSwapChain.cpp\n'
       '        ${gs}/Renderers/OpenGL/GLContext.cpp ${gs}/Renderers/OpenGL/GLContextWGL.cpp\n'
       '        ${gs}/Renderers/OpenGL/GLProgram.cpp ${gs}/Renderers/OpenGL/GLShaderCache.cpp\n'
       '        ${gs}/Renderers/OpenGL/GLState.cpp ${gs}/Renderers/OpenGL/GLStreamBuffer.cpp\n'
       '        ${gs}/Renderers/OpenGL/GSDeviceOGL.cpp ${gs}/Renderers/OpenGL/GSTextureOGL.cpp\n'
       '        ${WARRIORS_ROOT}/local/orochi_host_renderers.cpp)\n'
       '    add_library(pcsx2_glad STATIC "${PCSX2_3RD}/glad/src/gl.c" "${PCSX2_3RD}/glad/src/wgl.c")\n'
       '    target_include_directories(pcsx2_glad PUBLIC "${PCSX2_3RD}/glad/include")\n'
       '    target_compile_options(pcsx2_glad PRIVATE -w "SHELL:-include ${WARRIORS_ROOT}/local/pcsx2_glad_names.h")\n'
       '    target_compile_options(pcsx2_gs PRIVATE "SHELL:-include ${WARRIORS_ROOT}/local/pcsx2_glad_names.h")\n'),
      ('        "${PCSX2_3RD}/fast_float/include" "${PCSX2_3RD}/winwil/include" "${WARRIORS_ROOT}/src"\n',
       '        "${PCSX2_3RD}/fast_float/include" "${PCSX2_3RD}/winwil/include" "${WARRIORS_ROOT}/src"\n'
       '        "${PCSX2_3RD}/glad/include" "${PCSX2_3RD}/vulkan/include" "${OROCHI_DXHEADERS}/include"\n'
       '        "${OROCHI_SHADERC}/libshaderc/include"\n'),
      ('OVERRIDE_HOST_CACHE_LINE_SIZE=64 PCSX2_GS_NO_DX12\n',
       'OVERRIDE_HOST_CACHE_LINE_SIZE=64\n        ENABLE_OPENGL ENABLE_VULKAN D3D12MA_USING_DIRECTX_HEADERS\n'),
      ('    target_link_libraries(pcsx2_gs PRIVATE pcsx2_fmt pcsx2_cpuinfo pcsx2_imgui\n',
       '    target_link_libraries(pcsx2_gs PRIVATE pcsx2_fmt pcsx2_cpuinfo pcsx2_imgui pcsx2_glad opengl32 gdi32 version\n'),
      ('                "$<TARGET_FILE_DIR:ps2EntryRunner>/pcsx2-resources/shaders/common")\n',
       '                "$<TARGET_FILE_DIR:ps2EntryRunner>/pcsx2-resources/shaders/common"\n'
       '            COMMAND "${CMAKE_COMMAND}" -E copy_directory "${PCSX2_ROOT}/bin/resources/shaders/vulkan"\n'
       '                "$<TARGET_FILE_DIR:ps2EntryRunner>/pcsx2-resources/shaders/vulkan"\n'
       '            COMMAND "${CMAKE_COMMAND}" -E copy_directory "${PCSX2_ROOT}/bin/resources/shaders/opengl"\n'
       '                "$<TARGET_FILE_DIR:ps2EntryRunner>/pcsx2-resources/shaders/opengl")\n'))
# raylib (the built-in renderer and the setup program) carries its own glad with the same names, so PCSX2's
# copy gets its own: every name glad exports is renamed, for glad and for the GS that uses it.
glad = root / 'thirdparty/pcsx2/3rdparty/glad/include/glad'
names = sorted({m for h in ('gl.h', 'wgl.h') for line in (glad / h).read_text(encoding='utf8').splitlines()
                if line.startswith('GLAD_API_CALL') for m in re.findall(r'(\w+)\s*[;(]', line)[:1]})
assert len(names) > 1000, len(names)
(root / 'local').mkdir(exist_ok=True)
(root / 'local/pcsx2_glad_names.h').write_text(
    '#pragma once\n// ' + MARK + ': PCSX2\'s glad under names of its own (raylib has another glad).\n' +
    ''.join(f'#define {n} pcsx2_{n}\n' for n in names), encoding='utf8')

# MSVC turns a function pointer into void* by itself; clang for MinGW wants it spelled out.
patch('thirdparty/pcsx2/pcsx2/GS/Renderers/OpenGL/GLContextWGL.cpp',
      ('static void* GetProcAddressCallback(const char* name)\n',
       '// ' + MARK + ': explicit casts for clang (MinGW)\nstatic void* GetProcAddressCallback(const char* name)\n'),
      ('\tvoid* addr = wglGetProcAddress(name);\n', '\tvoid* addr = reinterpret_cast<void*>(wglGetProcAddress(name));\n'),
      ('\treturn ::GetProcAddress(GetModuleHandleA("opengl32.dll"), name);\n',
       '\treturn reinterpret_cast<void*>(::GetProcAddress(GetModuleHandleA("opengl32.dll"), name));\n'))
# For MinGW, DirectX-Headers declare the Direct3D 12 methods that return a struct with an out pointer instead,
# which is how such calls really work in that ABI. PCSX2 is written for MSVC's form; these are its calls.
def every(name, *swaps):
    path = root / name
    text = path.read_text(encoding='utf8')
    for old, new in swaps:
        assert old in text, (name, old)
        text = text.replace(old, new)
    path.write_bytes(text.encode('utf8'))


dx12 = 'thirdparty/pcsx2/pcsx2/GS/Renderers/DX12/'
every(dx12 + 'D3D12DescriptorHeapManager.cpp',
      ('m_heap_base_cpu = m_descriptor_heap->GetCPUDescriptorHandleForHeapStart();',
       'm_descriptor_heap->GetCPUDescriptorHandleForHeapStart(&m_heap_base_cpu); // ' + MARK),
      ('m_heap_base_gpu = m_descriptor_heap->GetGPUDescriptorHandleForHeapStart();',
       'm_descriptor_heap->GetGPUDescriptorHandleForHeapStart(&m_heap_base_gpu);'))
every(dx12 + 'GSDevice12.cpp',
      ('const LUID luid(m_device->GetAdapterLuid());', 'LUID luid; m_device->GetAdapterLuid(&luid); // ' + MARK),
      ('sdkVersion = config->GetDesc().SDKVersion;',
       'D3D12_DEVICE_CONFIGURATION_DESC config_desc; config->GetDesc(&config_desc); sdkVersion = config_desc.SDKVersion;'))
every(dx12 + 'GSTexture12.cpp',
      ('const D3D12_RESOURCE_ALLOCATION_INFO allocInfo = dev->GetDevice()->GetResourceAllocationInfo(0, 1, &desc.desc);',
       'D3D12_RESOURCE_ALLOCATION_INFO allocInfo; dev->GetDevice()->GetResourceAllocationInfo(&allocInfo, 0, 1, &desc.desc); // ' + MARK),
      ('const D3D12_RESOURCE_DESC desc = resource->GetDesc();', 'D3D12_RESOURCE_DESC desc; resource->GetDesc(&desc);'))
# DirectX-Headers' interface IDs for compilers other than MSVC (__uuidof through MinGW's __CRT_UUID_DECL).
pcsx2 = 'thirdparty/pcsx2/'
for name in ('pcsx2/GS/Renderers/DX11/D3D.cpp', 'pcsx2/GS/Renderers/DX12/D3D12Builders.h',
             'pcsx2/GS/Renderers/DX12/D3D12DescriptorHeapManager.h', 'pcsx2/GS/Renderers/DX12/D3D12ShaderCache.h',
             'pcsx2/GS/Renderers/DX12/D3D12StreamBuffer.h', '3rdparty/d3d12memalloc/include/D3D12MemAlloc.h'):
    every(pcsx2 + name, ('#include <directx/d3d12.h>',
                         '#include <directx/d3d12.h>\n#include <dxguids/dxguids.h> // ' + MARK))

# What the Vulkan and OpenGL renderers ask of the host, beyond what the port's pcsx2_host.cpp gives Direct3D 11.
(root / 'local/orochi_host_renderers.cpp').write_text('''// ''' + MARK + ''' (renderers.py): host functions the Vulkan and OpenGL renderers use.
#include "Host.h"
#include "BuildVersion.h"
#include <cstdarg>
#include <cstdio>
#include <string>

namespace BuildVersion
{
    int GitTagHi = 2, GitTagMid = 8, GitTagLo = 2; // the port's PCSX2: v2.8.2 (reported to the Vulkan driver)
}

void Host::AddOSDMessage(std::string message, float)
{
    std::fprintf(stderr, "[pcsx2] %s\\n", message.c_str());
}

void Host::ReportFormattedErrorAsync(const std::string_view title, const char *format, ...)
{
    char text[1024];
    va_list args;
    va_start(args, format);
    std::vsnprintf(text, sizeof(text), format, args);
    va_end(args);
    Host::ReportErrorAsync(title, text);
}

bool Host::GetBoolSettingValue(const char *section, const char *key, bool default_value)
{
    return Host::GetBaseBoolSettingValue(section, key, default_value);
}
''', encoding='utf8')

# ---- the game: start the chosen one, or Direct3D 11 when it can't ----
patch('src/pcsx2_gs_bridge.cpp',
      ('    void run(std::string resources, unsigned upscale, bool widescreen)\n',
       '    // ' + MARK + ': OROCHI_PCSX2_API (dx11, dx12, vulkan, opengl or sw) picks PCSX2\'s renderer.\n'
       '    GSRendererType orochiPcsx2Api()\n'
       '    {\n'
       '        const char *api = std::getenv("OROCHI_PCSX2_API");\n'
       '        const std::string name = api ? api : "dx11";\n'
       '        return name == "dx12" ? GSRendererType::DX12 : name == "vulkan" ? GSRendererType::VK\n'
       '             : name == "opengl" ? GSRendererType::OGL : name == "sw" ? GSRendererType::SW : GSRendererType::DX11;\n'
       '    }\n\n'
       '    void run(std::string resources, unsigned upscale, bool widescreen)\n'),
      ('        options.Renderer = GSRendererType::DX11;\n', '        options.Renderer = orochiPcsx2Api();\n'),
      ('        const bool open = GSopen(options, GSRendererType::DX11, s_privileged, GSVSyncMode::Disabled, false);\n',
       '        bool open = GSopen(options, options.Renderer, s_privileged, GSVSyncMode::Disabled, false);\n'
       '        if (!open && options.Renderer != GSRendererType::DX11)\n'
       '        {\n'
       '            std::fprintf(stderr, "[Orochi] The chosen PCSX2 renderer could not start; using Direct3D 11.\\n");\n'
       '            options.Renderer = GSRendererType::DX11;\n'
       '            _putenv_s("OROCHI_PCSX2_API", "dx11"); // for the line the game prints once it runs\n'
       '            open = GSopen(options, GSRendererType::DX11, s_privileged, GSVSyncMode::Disabled, false);\n'
       '        }\n'))
patch('src/pcsx2_runtime.cpp',
      ('    std::cout << "[Orochi] PCSX2 GS renderer (Direct3D 11), internal scale "',
       '    const char *api = std::getenv("OROCHI_PCSX2_API"); // ' + MARK + '\n'
       '    const std::string apiName = !api ? "Direct3D 11" : std::string(api) == "dx12" ? "Direct3D 12"\n'
       '        : std::string(api) == "vulkan" ? "Vulkan" : std::string(api) == "opengl" ? "OpenGL"\n'
       '        : std::string(api) == "sw" ? "Software" : "Direct3D 11";\n'
       '    std::cout << "[Orochi] PCSX2 GS renderer (" << apiName << "), internal scale "'))
patch('src/game_settings.cpp',
      ('    setDefault("OROCHI_RENDERER", settings.pcsx2 ? "pcsx2" : "auto");\n',
       '    setDefault("OROCHI_RENDERER", settings.pcsx2 ? "pcsx2" : "auto");\n'
       '    setDefault("OROCHI_PCSX2_API", settings.api); // ' + MARK + '\n'))

# ---- the settings file: pcsx2_api ----
patch('src/orochi_settings.h',
      ('    bool pcsx2 = kOrochiHasPcsx2;\n',
       '    bool pcsx2 = kOrochiHasPcsx2;\n'
       '    // ' + MARK + ': PCSX2\'s renderer: dx11, dx12, vulkan, opengl or sw (software).\n'
       '    std::string api = "dx11";\n'))
patch('src/orochi_settings.cpp',
      ('        else if (key == "mouse_buttons")\n',
       '        else if (key == "pcsx2_api") // ' + MARK + '\n'
       '            settings.api = value == "dx12" || value == "vulkan" || value == "opengl" || value == "sw" ? value : "dx11";\n'
       '        else if (key == "mouse_buttons")\n'),
      ('    file << "renderer=" << (settings.pcsx2 ? "pcsx2" : "own") << \'\\n\'\n',
       '    file << "renderer=" << (settings.pcsx2 ? "pcsx2" : "own") << \'\\n\'\n'
       '         << "pcsx2_api=" << settings.api << \'\\n\' // ' + MARK + '\n'))

# ---- the setup program: one Renderer row with all of them ----
CHOICES = r'''
    // ---- ''' + MARK + r''' (renderers.py): the Renderer row's choices, in order ----
    struct RendererChoice
    {
        bool pcsx2;
        const char *api, *name;
    };
    const RendererChoice kRendererChoices[] = {
        {true, "dx11", "PCSX2 Direct3D 11 (recommended)"}, {true, "dx12", "PCSX2 Direct3D 12"},
        {true, "vulkan", "PCSX2 Vulkan"}, {true, "opengl", "PCSX2 OpenGL"},
        {true, "sw", "PCSX2 Software"}, {false, "dx11", "Built-in"},
    };
    constexpr int kRendererChoiceCount = sizeof(kRendererChoices) / sizeof(kRendererChoices[0]);
    int rendererChoice(const OrochiSettings &s)
    {
        for (int index = 0; index < kRendererChoiceCount; ++index)
            if (kRendererChoices[index].pcsx2 == s.pcsx2 && (!s.pcsx2 || s.api == kRendererChoices[index].api))
                return index;
        return 0;
    }
    const char *kRendererHelp =
        "Direct3D 11 is the safe choice. Direct3D 12 and Vulkan are newer and can run faster on some graphics cards; "
        "OpenGL is another option if those show problems. Software draws on the processor: slowest and without higher "
        "resolution, but closest to the PS2 when the others show glitches. Built-in is the port's own, at 640x448. "
        "If the chosen one can't start, the game uses Direct3D 11.";

'''
patch('src/setup_screen.cpp',
      ('    enum class Outcome\n', CHOICES + '    enum class Outcome\n'),
      ('        bool enabled(Row row) const\n        {\n',
       '        bool enabled(Row row) const\n        {\n'
       '            if ((row == Row::Scale || row == Row::SeamFix) && m_settings.pcsx2 && m_settings.api == "sw")\n'
       '                return false; // ' + MARK + ': the software renderer draws at the PS2\'s own resolution\n'),
      ('        std::string value(Row row) const\n        {\n',
       '        std::string value(Row row) const\n        {\n'
       '            if (row == Row::Renderer && kHasPcsx2) // ' + MARK + '\n'
       '                return kRendererChoices[rendererChoice(m_settings)].name;\n'),
      ('        static const char *help(Row row)\n        {\n',
       '        static const char *help(Row row)\n        {\n'
       '            if (row == Row::Renderer && kHasPcsx2) // ' + MARK + '\n'
       '                return kRendererHelp;\n'),
      ('            if (!enabled(row))\n                return;\n',
       '            if (!enabled(row))\n                return;\n'
       '            if (row == Row::Renderer) // ' + MARK + '\n'
       '            {\n'
       '                const int count = kRendererChoiceCount;\n'
       '                const RendererChoice &next = kRendererChoices[(rendererChoice(m_settings) + direction + count) % count];\n'
       '                m_settings.pcsx2 = next.pcsx2;\n'
       '                m_settings.api = next.api;\n'
       '                m_settings.windowSize = std::min<int>(m_settings.windowSize, static_cast<int>(m_settings.sizes().size()) - 1);\n'
       '                return;\n'
       '            }\n'))
print('GS: Direct3D 12, Vulkan and OpenGL added; the renderer is chosen in the setup program')
