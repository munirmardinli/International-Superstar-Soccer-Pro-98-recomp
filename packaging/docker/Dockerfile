# Linux x86-64 builder for ISS Pro '98 Recomp.
# The image holds only the toolchain. The project and the disc are mounted
# at run time. Neither the disc nor generated game C is copied into the image.

FROM ubuntu:24.04

LABEL org.opencontainers.image.source="https://github.com/munirmardinli/iss-pro-98-recomp"
LABEL org.opencontainers.image.description="Linux x86-64 builder for ISS Pro '98 Recomp"

ENV DEBIAN_FRONTEND=noninteractive
ENV APPIMAGE_EXTRACT_AND_RUN=1

RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        ca-certificates \
        cmake \
        curl \
        file \
        git \
        ninja-build \
        pkg-config \
        python3 \
        xz-utils \
        zlib1g-dev \
        libasound2-dev \
        libpulse-dev \
        libaudio-dev \
        libfribidi-dev \
        libjack-dev \
        libsndio-dev \
        libx11-dev \
        libxext-dev \
        libxrandr-dev \
        libxcursor-dev \
        libxfixes-dev \
        libxi-dev \
        libxss-dev \
        libxtst-dev \
        libxkbcommon-dev \
        libdrm-dev \
        libgbm-dev \
        libgl1-mesa-dev \
        libgles2-mesa-dev \
        libegl1-mesa-dev \
        libdbus-1-dev \
        libibus-1.0-dev \
        libudev-dev \
        libthai-dev \
        libusb-1.0-0-dev \
        libpipewire-0.3-dev \
        libwayland-dev \
        libdecor-0-dev \
    && rm -rf /var/lib/apt/lists/*

RUN curl -fsSL -o /usr/local/bin/appimagetool \
        https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage \
    && chmod +x /usr/local/bin/appimagetool

WORKDIR /work
