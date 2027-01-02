<div align="center">

<img src="assets/header.svg" alt="TorMirror — Official Tor distribution files, mirrored automatically" width="100%">

<br>

[![Latest Tor Version](https://img.shields.io/github/v/release/abbas-bachari/TorMirror?filter=tor-expert-bundle-*&display_name=tag&label=Latest%20Tor%20Version)](https://github.com/abbas-bachari/TorMirror/releases)
[![Latest GeoIP](https://img.shields.io/badge/dynamic/json?url=https://raw.githubusercontent.com/abbas-bachari/TorMirror/main/metadata.json&query=$.geoip.version&label=Latest%20GeoIP&color=blue)](https://github.com/abbas-bachari/TorMirror/releases)
[![Last Updated](https://img.shields.io/badge/dynamic/json?url=https://raw.githubusercontent.com/abbas-bachari/TorMirror/main/metadata.json&query=$.updated_at_display&label=Last%20Updated&color=green)](https://github.com/abbas-bachari/TorMirror)

**A simple, automated mirror for official Tor distribution files.**

[Latest Versions](#latest-mirror-status) · [Official Sources](#official-sources) · [Releases](https://github.com/abbas-bachari/TorMirror/releases) · [Metadata](https://raw.githubusercontent.com/abbas-bachari/TorMirror/main/metadata.json)

</div>

---

<!-- MIRROR_STATUS_START -->
## Latest mirror status

| Component | Mirrored version | Release |
|:--|:--:|:--|
| **Tor Expert Bundle** | `16.0.4` | [Download / Assets](https://github.com/abbas-bachari/TorMirror/releases/tag/tor-expert-bundle-16.0.4) |
| **GeoIP + GeoIP6** | `20270101T000100Z` | [Download / Assets](https://github.com/abbas-bachari/TorMirror/releases/tag/geoip-20270101T000100Z) |

<div align="center">

_Last successful synchronization (UTC):_ **2027-01-02 06:46 UTC**

</div>
<!-- MIRROR_STATUS_END -->

## Overview

TorMirror checks the official Tor Project distribution sources, downloads updated Tor Expert Bundle archives and GeoIP databases, verifies Tor archive signatures, and publishes the files as versioned GitHub Releases.

> [!IMPORTANT]
> GitHub is used only as the destination mirror. All mirrored files are downloaded from official Tor Project sources; no third-party download mirrors are used.

## What is mirrored?

| Package | Contents |
|:--|:--|
| **Tor Expert Bundle** | Stable archives for supported Windows, GNU/Linux, and macOS architectures, together with their detached `.asc` signatures. |
| **GeoIP** | The official `geoip` and `geoip6` database files. |

## Official sources

| Content | Source |
|:--|:--|
| Tor Expert Bundle | [download.torproject.org/tor](https://download.torproject.org/tor/) |
| GeoIP / GeoIP6 | [Tor Project GeoIP data](https://tpo.pages.torproject.net/network-health/metrics/geoip-data/) |

## Automation workflow

GitHub Actions checks for updates every 12 hours. You can also start an update manually:

1. Open the repository's **Actions** tab.
2. Select **Update TorMirror**.
3. Choose **Run workflow** on the `main` branch.

When an update runs, TorMirror:

1. Reads the official Tor Project indexes and detects the latest versions.
2. Downloads the required archives and database files.
3. Verifies each Tor Expert Bundle archive using its detached OpenPGP signature and the pinned signing-key fingerprint.
4. Calculates SHA-256 hashes for the mirrored files.
5. Publishes versioned GitHub Releases and refreshes `metadata.json` and this README.

If download or signature verification fails, the workflow stops instead of publishing an unverified Tor archive.

## Using the mirror

- **[Browse all releases](https://github.com/abbas-bachari/TorMirror/releases)** — download files for a specific version.
- **[Latest metadata](https://raw.githubusercontent.com/abbas-bachari/TorMirror/main/metadata.json)** — machine-readable versions, release links, source URLs, file sizes, SHA-256 hashes, and signature-verification status.

Release tags use separate version streams:

- `tor-expert-bundle-<version>`
- `geoip-<database-version>`

## Security and integrity

- Tor Expert Bundle archives are verified against detached OpenPGP signatures.
- The expected Tor signing-key fingerprint is pinned in `scripts/update.py`.
- SHA-256 hashes are recorded in `metadata.json` for integrity checks.
- GeoIP files are fetched only from the official Tor Project page. Their hashes are recorded; detached signatures are not currently provided for these raw database files on that page.

A successful mirror run confirms that the Tor archive signature matches the pinned key. Consumers should also verify downloaded files against the SHA-256 values in `metadata.json`.

## Project structure

```text
TorMirror/
├── .github/
│   └── workflows/
│       └── update.yml
├── assets/
│   └── header.svg
├── scripts/
│   └── update.py
├── metadata.json
└── README.md
```

## Disclaimer

TorMirror is an independent community project and is not affiliated with or endorsed by the Tor Project. Tor Project remains the original publisher and source of all mirrored files.

---

<div align="center">

**Reliable access to official Tor distribution files.**

</div>
