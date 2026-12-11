# Linux build environment that produces Windows x64 programs with llvm-mingw.
# The port itself targets MSVC 2022; port_cmake.py and port_sources.py adapt it.
# The native clang builds the recompiler and the VU1 decode exporter, which run during the build
# (the exporter links the port's runtime, hence the X11/OpenGL/FFmpeg development packages).
FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
        bash ca-certificates curl git python3 unzip xz-utils cmake ninja-build clang lld g++ pkg-config \
        libgl-dev libx11-dev libxrandr-dev libxinerama-dev libxcursor-dev libxi-dev \
        libavcodec-dev libavformat-dev libavutil-dev libswresample-dev libswscale-dev \
 && rm -rf /var/lib/apt/lists/*

ARG LLVM_MINGW=20261006
ARG LLVM_MINGW_SHA256=5f9c6ed95b2d4bdb2869a488c5fd5857fbdabcf288a0aa3eb1da43f6a08d8ab4
RUN curl -fsSL -o /tmp/m.tar.xz https://github.com/mstorsjo/llvm-mingw/releases/download/${LLVM_MINGW}/llvm-mingw-${LLVM_MINGW}-ucrt-ubuntu-22.04-x86_64.tar.xz \
 && echo "${LLVM_MINGW_SHA256}  /tmp/m.tar.xz" | sha256sum -c - \
 && mkdir /opt/llvm-mingw \
 && tar xJf /tmp/m.tar.xz -C /opt/llvm-mingw --strip-components=1 \
 && rm /tmp/m.tar.xz
