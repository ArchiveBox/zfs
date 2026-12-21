<p align="center">
  <a href="https://archivebox.io"><img src="https://archivebox.io/icon.png" height="64" alt="ArchiveBox"></a>
  &nbsp;&nbsp;&nbsp;
  <a href="https://openzfs.org/"><img src="https://openzfs.github.io/openzfs-docs/_static/img/logo/480px-Open-ZFS-Secondary-Logo-Colour-halfsize.png" height="64" alt="OpenZFS"></a>
</p>

<p align="center">
  <strong>ArchiveBox/zfs</strong> &nbsp;·&nbsp; A fork of <a href="https://github.com/openzfs/zfs">OpenZFS</a> for faster small writes, less write amplification and faster directory scans.
</p>

<p align="center">
  <a href="https://github.com/ArchiveBox/zfs/tree/benchmarks">Benchmarks</a> ·
  <a href="https://github.com/ArchiveBox/zfs/tree/benchmarks/zil">Chrome cache trace</a> ·
  <a href="#installation">Installation</a> ·
  <a href="#supported-kernels-and-distributions">Supported kernels</a>
</p>

ArchiveBox saves downloads in small chunks, reuses SQLite journals and scans thousands of small directories. These patches reduce memory copies as files grow, skip obsolete journal writes and avoid opening a directory’s ZAP twice to confirm the end of a listing.

**Choose a branch to try a patch.** `master` tracks upstream OpenZFS with this README.

| Branch | What changes | Review |
| --- | --- | --- |
| [`zfs-write-growth`](https://github.com/ArchiveBox/zfs/tree/zfs-write-growth) | Copies the first block less often as a file grows. | [#20331](https://github.com/openzfs/zfs/pull/20331) |
| [`zil-truncate`](https://github.com/ArchiveBox/zfs/tree/zil-truncate) | Skips deferred writes discarded by a truncate to zero. | [#20344](https://github.com/openzfs/zfs/pull/20344) |
| [`dmu-tx-write`](https://github.com/ArchiveBox/zfs/tree/dmu-tx-write) | Skips empty root ZIOs for cached overwrites. | [#20332](https://github.com/openzfs/zfs/pull/20332) |
| [`readdir-eof`](https://github.com/ArchiveBox/zfs/tree/readdir-eof) | Reuses the last end-of-directory offset on Linux. | [#20345](https://github.com/openzfs/zfs/pull/20345) |
| [`dbufstats-objset`](https://github.com/ArchiveBox/zfs/tree/dbufstats-objset) | Counts only the ARC test dataset's buffers. | [#20333](https://github.com/openzfs/zfs/pull/20333) |

```sh
git clone --branch zfs-write-growth https://github.com/ArchiveBox/zfs.git
```

| Workload | Individual patch results across three Linux guests |
| --- | --- |
| [8 KiB appends to 4 MiB files](https://github.com/ArchiveBox/zfs/blob/benchmarks/x86_64.txt) · 4 MiB records | **4.28–5.30× faster** through `sync(2)` |
| [1,698 files](https://github.com/ArchiveBox/zfs/blob/benchmarks/x86_64.txt) · 1 KiB writes, 1 MiB records | **1.21–1.26× faster** through `sync(2)` |
| [Chrome cache replay](https://github.com/ArchiveBox/zfs/blob/benchmarks/zil/journal.png) · 30,981 writes to six files | **25–28% fewer bytes** written to the guest disk |
| [4 KiB overwrites](https://github.com/ArchiveBox/zfs/blob/benchmarks/x86_64.txt) · warm cache, 128 KiB records | **7–11% less system CPU time** before sync |
| [12,000 directories](https://github.com/ArchiveBox/zfs/blob/benchmarks/readdir/readdir.png) · 23,844 entries, warm cache | **1.10–1.34× faster** listings with LZ4 |

[Compare all four patches with stock ZFS and ext4](https://github.com/ArchiveBox/zfs/blob/benchmarks/combined/results.txt). To reproduce the benchmark build, apply the [combined patch](https://github.com/ArchiveBox/zfs/blob/benchmarks/combined/combined.patch) to [OpenZFS `8596f6343`](https://github.com/openzfs/zfs/commit/8596f6343cf1a78f5d1608e4c514ac7e5122a1b0).

Record size matters. In [separate runs timed through `zpool sync`](https://github.com/ArchiveBox/zfs/blob/benchmarks/x86_64.txt), 8 KiB appends ran 3.49–5.60× as fast with 4 MiB records and 0.89–0.98× as fast with 128 KiB records. At 128 KiB, one append already covers the growth step.

[![codecov](https://codecov.io/gh/openzfs/zfs/branch/master/graph/badge.svg)](https://codecov.io/gh/openzfs/zfs)
[![coverity](https://scan.coverity.com/projects/1973/badge.svg)](https://scan.coverity.com/projects/openzfs-zfs)

# Official Resources

  * [Documentation](https://openzfs.github.io/openzfs-docs/) - for using and developing this repo
  * [ZoL site](https://zfsonlinux.org) - Linux release info & links
  * [Mailing lists](https://openzfs.github.io/openzfs-docs/Project%20and%20Community/Mailing%20Lists.html)
  * [OpenZFS site](https://openzfs.org/) - for conference videos and info on other platforms (illumos, OSX, Windows, etc)

# Installation

Full documentation for installing OpenZFS on your favorite operating system can
be found at the [Getting Started Page](https://openzfs.github.io/openzfs-docs/Getting%20Started/index.html).

# Contribute & Develop

We have a separate document with [contribution guidelines](./.github/CONTRIBUTING.md).

We have a [Code of Conduct](./CODE_OF_CONDUCT.md).

# Release

OpenZFS is released under a CDDL license.
For more details see the NOTICE, LICENSE and COPYRIGHT files; `UCRL-CODE-235197`

# Supported Kernels and Distributions

## Linux

Given the wide variety of Linux environments, we prioritize development and testing on stable, supported kernels and distributions.

### Kernel ([kernel.org](https://kernel.org))

All **longterm** kernels from [kernel.org](https://kernel.org) are supported. **stable** kernels are usually supported in the next OpenZFS release.

**Supported longterm kernels**: **6.18**, **6.12**, **6.6**, **6.1**, **5.15**, **5.10**.

### Red Hat Enterprise Linux (RHEL)

All RHEL (and compatible systems: AlmaLinux OS, Rocky Linux, etc) on the **full** or **maintenance** support tracks are supported.

**Supported RHEL releases**: **8.10**, **9.7**, **10.1**.

### Ubuntu

All Ubuntu **LTS** releases are supported.

**Supported Ubuntu releases**: **26.04 “Resolute”**, **24.04 “Noble”**, **22.04 “Jammy”**.

### Debian

All Debian **stable** and **LTS** releases are supported.

**Supported Debian releases**: **13 “Trixie”**, **12 “Bookworm”**, **11 “Bullseye”**.

### Other Distributions

Generally, if a distribution is following an LTS kernel, it should work well with OpenZFS.

## FreeBSD

All FreeBSD releases receiving [security support](https://www.freebsd.org/security/#sup) are supported by OpenZFS.

**Supported FreeBSD releases**: **15.2**, **14.4**.
