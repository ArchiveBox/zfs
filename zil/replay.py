"""Replay all six files in an isolated Linux guest using /dev/vda.
Supply /input (48 MiB of source tar data) and /writes.txt (file name,
offset, write length and file size before each write, in bytes).

For stock and prune use a fresh spool pool with a 128K dataset mounted
at /mnt/128K. Each pass sets guest module limits until the module is
unloaded. For ext4 use /mnt/128K on an empty ext4 filesystem.

REPLAY columns give build, mode, trial, ms before and after sync, device
bytes then and after draining, needcopy count, needcopy bytes and total
ITX count. The report uses sync rows. Pool rows use zpool sync and high
rows use sync(2) with four times the dirty data and write log limits.
"""

import os, sys, time

tag = sys.argv[1]
data = memoryview(open("/input", "rb").read())
events = []
starts = {}
for line in open("/writes.txt"):
    key, p, n, old = line.split()
    p, n, old = map(int, (p, n, old))
    assert key in [
        "sqldb" + str(i) + suffix for i in range(3) for suffix in ("", "-journal")
    ]
    starts.setdefault(key, old)
    events.append((key, p, n, old))


def sectors():
    return int(open("/sys/block/vda/stat").read().split()[6])


def stats():
    if tag == "ext4":
        return (0, 0, 0)
    st = {
        a[0]: int(a[-1])
        for line in open("/proc/spl/kstat/zfs/zil")
        if (a := line.split()) and a[0].startswith("zil_")
    }
    return tuple(
        st[k]
        for k in ("zil_itx_needcopy_count", "zil_itx_needcopy_bytes", "zil_itx_count")
    )


def drain():
    if tag == "ext4":
        os.sync()
    else:
        assert os.system("zpool sync spool") == 0


for rec in ["128K"]:
    for mode in ("sync", "pool", "high"):
        if tag != "ext4":
            limit = 384 if mode == "high" else 96
            for key, num in [
                ("wrlog_data_max", limit << 21),
                ("dirty_data_max", limit << 20),
            ]:
                path = "/sys/module/zfs/parameters/zfs_" + key
                open(path, "w").write(str(num))
                assert int(open(path).read()) == num
        root = "/mnt/" + rec + "/"
        for trial in range(2):
            fds = {}
            initial = {}
            for i, (k, sz) in enumerate(starts.items()):
                fd = os.open(root + k, os.O_CREAT | os.O_EXCL | os.O_RDWR, 0o600)
                off = i * 5000000
                initial[k] = bytearray(data[off : off + sz])
                assert os.write(fd, initial[k]) == sz
                fds[k] = fd
            drain()
            writes = []
            at = 0
            for k, p, n, old in events:
                if at + n > len(data):
                    at = 0
                chunk = data[at : at + n]
                at += n
                buf = initial[k]
                if len(buf) != old:
                    writes.append((fds[k], -1, old))
                    if old < len(buf):
                        del buf[old:]
                    else:
                        buf.extend(bytes(old - len(buf)))
                if p > len(buf):
                    buf.extend(bytes(p - len(buf)))
                buf[p : p + n] = chunk
                writes.append((fds[k], p, chunk))
            drain()
            st = stats()
            before = sectors()
            t0 = time.monotonic_ns()
            for fd, p, chunk in writes:
                if p < 0:
                    os.ftruncate(fd, chunk)
                else:
                    assert os.pwrite(fd, chunk, p) == len(chunk)
            t1 = time.monotonic_ns()
            if mode == "pool":
                drain()
            else:
                os.sync()
            t2 = time.monotonic_ns()
            size = (sectors() - before) * 512
            z = tuple(y - x for x, y in zip(st, stats()))
            drain()
            total = (sectors() - before) * 512
            for k, fd in fds.items():
                assert os.pread(fd, len(initial[k]) + 1, 0) == initial[k], k
                os.close(fd)
                os.unlink(root + k)
            print(
                "REPLAY",
                tag,
                mode,
                trial,
                round((t1 - t0) * 1e-6, 3),
                round((t2 - t0) * 1e-6, 3),
                size,
                total,
                *z,
                flush=True,
            )
