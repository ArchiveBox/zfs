<p align="center">
  <a href="https://archivebox.io"><img src="https://archivebox.io/icon.png" height="64" alt="ArchiveBox"></a>
  &nbsp;&nbsp;&nbsp;
  <a href="https://openzfs.org/"><img src="https://openzfs.github.io/openzfs-docs/_static/img/logo/480px-Open-ZFS-Secondary-Logo-Colour-halfsize.png" height="64" alt="OpenZFS"></a>
</p>

<p align="center">
  <strong>ArchiveBox/zfs</strong> &nbsp;·&nbsp; A fork of <a href="https://github.com/openzfs/zfs">OpenZFS</a> for faster small writes and less write amplification.
</p>

<p align="center">
  <a href="https://github.com/ArchiveBox/zfs/tree/benchmarks">Benchmarks</a> ·
  <a href="https://github.com/ArchiveBox/zfs/tree/benchmarks/zil">Chrome cache trace</a> ·
  <a href="#installation">Installation</a> ·
  <a href="#supported-kernels-and-distributions">Supported kernels</a>
</p>

ArchiveBox writes downloads in small chunks while the browser repeatedly overwrites cache files and reuses SQLite journals. These patches reduce copying in memory, repeated writes to the intent log and CPU time spent preparing overwrites.

**Choose a branch to try a patch.** `master` tracks upstream OpenZFS with this README. Each branch below carries its own change for review and benchmarking.

| Branch | What changes | Review |
| --- | --- | --- |
| [`zfs-write-growth`](https://github.com/ArchiveBox/zfs/tree/zfs-write-growth) | Grows the first block in larger steps so small appends copy the file's contents fewer times. | [#20331](https://github.com/openzfs/zfs/pull/20331) |
| [`zil-truncate`](https://github.com/ArchiveBox/zfs/tree/zil-truncate) | Skips logging deferred writes that a truncate to zero discards before the next commit. | [Patch](https://github.com/ArchiveBox/zfs/commit/e45daebf7b6088f0cda30b55f11d9918442c7ce9) |
| [`dmu-tx-write`](https://github.com/ArchiveBox/zfs/tree/dmu-tx-write) | Avoids allocating a root ZIO when a cached overwrite needs no disk read. | [#20332](https://github.com/openzfs/zfs/pull/20332) |
| [`dbufstats-objset`](https://github.com/ArchiveBox/zfs/tree/dbufstats-objset) | Keeps buffers from unrelated datasets out of the ARC test's counts. | [#20333](https://github.com/openzfs/zfs/pull/20333) |

```sh
git clone --branch zfs-write-growth https://github.com/ArchiveBox/zfs.git
```

| Workload | Result across three Linux guests |
| --- | --- |
| [8 KiB appends to 4 MiB files](https://github.com/ArchiveBox/zfs/blob/benchmarks/x86_64.txt) · 4 MiB records | **4.28–5.30× faster** through `sync(2)` |
| [1,698 files at their original sizes](https://github.com/ArchiveBox/zfs/blob/benchmarks/x86_64.txt) · 1 KiB writes, 1 MiB records | **1.21–1.26× faster** through `sync(2)` |
| [Chrome cache replay](https://github.com/ArchiveBox/zfs/blob/benchmarks/zil/journal.png) · 30,981 writes to six files | **25–28% fewer bytes** written to the guest disk |
| [4 KiB overwrites](https://github.com/ArchiveBox/zfs/blob/benchmarks/x86_64.txt) · warm cache, 128 KiB records | **7–11% less system CPU time** before pool sync |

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
