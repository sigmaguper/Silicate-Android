# Silicate Android port

Android ARM64 CI configuration for Geometry Dash 2.2091 and Geode 6.1.0.

## Source

The workflow checks out the public upstream Silicate source at the pinned revision:

- Repository: https://github.com/mosquared2055-star/silicate-android
- Commit: `9ff666f5480e9285018803e8e7b7593dca553882`

The upstream project is licensed under GNU GPL v3. This repository contains the Android port build configuration and does not claim authorship of upstream code.

## Build

Open **Actions → Build Silicate Android ARM64 → Run workflow**. The workflow:

1. Checks out the pinned source and its submodules.
2. Sets Geode to `6.1.0` and Android Geometry Dash to `2.2091`.
3. Builds the `Android64` target with Android NDK `29.0.14206865` using the official Geode build action.
4. Uploads the generated `.geode` package as an Actions artifact.

A successful workflow run is required before the package can be considered installable. Compatibility with Geode 6.1.0 / GD 2.2091 has not yet been established by a successful build.
