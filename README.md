<div align="center">

# 🧅 TorMirror

**A lightweight, automated mirror of official Tor distribution files.**

Tor Expert Bundle · GeoIP · GeoIP6

[![Update Mirror](https://github.com/abbas-bachari/TorMirror/actions/workflows/update.yml/badge.svg)](https://github.com/abbas-bachari/TorMirror/actions/workflows/update.yml)
![GitHub release](https://img.shields.io/github/v/release/abbas-bachari/TorMirror?display_name=tag)
![License](https://img.shields.io/badge/license-MIT-blue.svg)

</div>

<!-- MIRROR_STATUS_START -->
## Latest mirrored versions

| Component | Latest version | Release |
|---|---:|---|
| Tor Expert Bundle | **16.0.4** | [View release](https://github.com/abbas-bachari/TorMirror/releases/tag/tor-expert-bundle-16.0.4) |
| GeoIP / GeoIP6 | **20261228T001200Z** | [View release](https://github.com/abbas-bachari/TorMirror/releases/tag/geoip-20261228T001200Z) |

**Last successful sync (UTC):** 2026-12-29T02:31:25Z
<!-- MIRROR_STATUS_END -->

---

## About

TorMirror automatically checks the official Tor Project distribution sources, downloads new Tor Expert Bundle and GeoIP database releases, verifies the Tor bundle signatures, and republishes the files as GitHub Releases.

**GitHub is used only as the destination mirror.** All mirrored files are retrieved from official Tor Project sources.

## Official sources

| Content | Official source |
|---|---|
| Tor Expert Bundle | <https://download.torproject.org/tor/> |
| GeoIP and GeoIP6 | <https://tpo.pages.torproject.net/network-health/metrics/geoip-data/> |

No third-party binary or GeoIP download source is used.

## What is mirrored?

### Tor Expert Bundle

The workflow discovers the stable platform packages published on the official Tor download index. Supported platforms are determined by the official index and currently include:

- Windows — i686 and x86_64
- GNU/Linux — x86_64 and aarch64
- macOS — x86_64 and aarch64

The corresponding `.asc` signature files are mirrored alongside the archives.

### GeoIP databases

The latest official database files are mirrored:

- `geoip`
- `geoip6`

The GeoIP database version is read from the official Tor Project GeoIP page.

## Automation

GitHub Actions runs automatically every 12 hours. It can also be started manually from the **Actions** tab using **Update TorMirror → Run workflow**.

For each run, TorMirror:

1. Checks the official Tor Project indexes.
2. Detects the current stable Expert Bundle and GeoIP database versions.
3. Downloads only when a new version needs to be mirrored.
4. Verifies Expert Bundle OpenPGP signatures against the pinned Tor Browser Developers signing-key fingerprint.
5. Calculates SHA-256 hashes for all mirrored files.
6. Publishes new versioned GitHub Releases.
7. Updates [`metadata.json`](metadata.json).

If a download or verification step fails, the workflow stops rather than publishing the unverified Tor archive.

## Using the mirror

### Latest metadata

the metadata file is available at:

```text
https://raw.githubusercontent.com/abbas-bachari/TorMirror/main/metadata.json
```

### Releases

Browse all mirrored versions from the repository's **Releases** page.

Release tags use separate version streams:

- `tor-expert-bundle-<version>`
- `geoip-<database-version>`

The metadata file contains the release URLs, source URLs, file names, file sizes, SHA-256 hashes, and signature-verification status.

## Trust and verification

- Tor Expert Bundle archives are checked using their official detached OpenPGP signatures.
- The signing-key fingerprint is pinned in `scripts/update.py` to prevent silently trusting a different key.
- SHA-256 hashes are recorded in `metadata.json` for download-integrity checks.
- GeoIP files are downloaded only from the official Tor Project GeoIP page. Their SHA-256 values are recorded; the official page does not currently provide detached signatures for these raw files.

A successful mirror operation confirms that the Tor archive signature matched the pinned key. Consumers should still verify downloaded files against the hashes in `metadata.json`.

## Project structure

```text
TorMirror/
├── .github/
│   └── workflows/
│       └── update.yml
├── scripts/
│   └── update.py
├── metadata.json
├── .gitignore
└── README.md
```

## Notes

- TorMirror is an independent automation project and is not an official Tor Project service.
- Tor Project remains the original publisher and source of all mirrored files.
- GitHub Actions scheduled runs may be delayed during periods of high platform load.
- Keep previous releases available so clients can roll back when necessary.

---

<div align="center">

**Built to make official Tor distribution files easier to access.**

</div>
