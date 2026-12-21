"""Print median timings and guest disk traffic from the WAL replays."""
from collections import defaultdict
from pathlib import Path
from statistics import median

root = Path(__file__).parent
counts = dict(wal=2044, small=28043, large=129, aligned=2048, shuffle=2044)


def load(run):
    data = defaultdict(list)
    for line in (root / (run + '.log')).read_text().splitlines():
        if line.startswith('Guest '):
            guest = int(line.split()[1])
        if line.startswith('WAL '):
            (_, build, trace, trial, n, writes, elapsed, cpu, rd, wr,
             misses, prefetch, hits) = line.split()
            assert int(n) == counts[trace]
            data[guest, trace, build].append((float(writes), float(elapsed),
                float(cpu), int(rd) / 1e6, int(wr) / 1e6, int(prefetch)))
    return data


def show(label, data, builds, samples):
    print()
    print(label)
    print('VM trace   build      n    write    fsync     min      max     cpu   read     wr   pfmiss   ratio')
    for guest in (1, 2, 3):
        for trace in counts:
            stock = median(row[1] for row in data[guest, trace, 'stock'])
            for build in builds:
                rows = data[guest, trace, build]
                assert len(rows) == samples
                write, elapsed, cpu, rd, wr, pf = map(median, zip(*rows))
                times = [row[1] for row in rows]
                print(f'{guest:2} {trace:7} {build:8} {samples:3} {write:8.1f} '
                      f'{elapsed:8.1f} {min(times):7.1f} {max(times):8.1f} '
                      f'{cpu:7.1f} {rd:6.2f} {wr:6.2f} {pf:8.1f} {stock/elapsed:6.2f}x')


first, reverse = load('prefetch'), load('reverse')
common = ('stock', 'prefetch', 'ext4')
# Only these three builds participated in both load orders.
combined = {k: rows + reverse[k] for k, rows in first.items()}

if __name__ == "__main__":
    print("""PostgreSQL WAL overwrite replay on Linux x86-64
OpenZFS 879cb38655bcb2fa662a0f4b3b0fcde66bcc05dd and two experimental patches

The trace records offsets and lengths for three complete 16 MiB segments.
Each replay replaces existing bytes in order with data from a source archive.
wal       2,044 writes, 1,189 records need their old contents
small    28,043 writes, including 26,252 writes of 112 bytes
large       129 aligned writes
aligned   2,048 full 8 KiB writes
shuffle   the same operations as wal in a fixed random order

Times in ms. Medians over n trials. The write column ends at the last pwrite.
fsync, min and max include one fsync at the end of the file. The ratio is
stock median divided by the row median through fsync. CPU is process time
during writes. Guest disk read and written MB include a subsequent drain.
pfmiss counts ARC prefetch_data_misses, including transaction checks.
Raw log fields after WAL are build, trace, trial, calls, write ms, elapsed ms,
CPU ms, read bytes, written bytes, demand misses, prefetch misses, demand hits.

Each guest ran Linux 6.8.0-151 with two vCPUs, 896 MiB RAM and a virtio disk
backed by a ZFS file with QEMU cache=none. ZFS used 8 KiB records, ashift=12,
LZ4, sync=standard except in disabled.log, a 320 MiB ARC limit and a 96 MiB dirty data limit.
Each module load covered two trials on separate files in opposite trace order.
After seeding, each filesystem was unmounted and remounted. ZFS was exported,
unloaded, reloaded and imported. Every file was read back and compared.
guest-init.txt records the disposable guest setup and formats /dev/vda1.
The first 48 MiB of git archive in ArchiveBox/ArchiveBox at
797b73967802b21157e0f7928e0f31e72eeb30d0 supplied /input. SHA-256
196f05ef3a58962b6bd66bbf5457c711a30b85653f778f91d444e50ae47c0d53

On the live PostgreSQL dataset (device 37), profile/pg.log groups writes
by device and membership in pg_wal. profile/wal.log gives cumulative us
per function in a separate sample. Nested times overlap. profile/wal-read.log
groups writes by adjacency to the preceding end offset and whether zio_read
ran in dmu_tx_count_write. All three traces cover separate sample windows.

The first and reverse runs used default prefetch distances. For one and four
the guest set zfetch_max_distance to 8192 and 32768 bytes respectively after
each load of the prefetch build. The stock build kept its defaults.""")
    show('Both load orders, default distances', combined, common, 8)
    show('First run', first, common, 4)
    show('Reverse run with the sub-record experiment', reverse,
         ('stock', 'prefetch', 'narrow', 'ext4'), 4)
    for run in ('one', 'four'):
        show(f'{run}.log', load(run), ('stock', 'prefetch'), 4)

    show("Guest sync=disabled, fsync returns without waiting for stable storage",
         load('disabled'), ('stock', 'narrow'), 4)
