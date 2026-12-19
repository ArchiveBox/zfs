"""Run inside a disposable Linux guest with an empty dataset on /mnt/db.
The guest uses /dev/vda for the test pool and a RAM filesystem for /tmp.
Supply /input (48 MiB of source tar data) and /writes.txt (file name,
offset, write length and file size before each write, in bytes).

Run with arguments stock or prune and one phase at a time. Run start
before pool sync and freeze to put the original data in the main pool.
Run write while frozen, then export, import and remount before verify
so that reading the files checks what replay actually restored.

JOURNAL columns give build, operations, ms before and after fsync,
device bytes, needcopy count, needcopy bytes and total ITX count.
"""

import os, sys, time

root = "/mnt/db/"
tag, phase = sys.argv[1:]


def stats():
    st = {
        a[0]: int(a[-1])
        for line in open("/proc/spl/kstat/zfs/zil")
        if (a := line.split()) and a[0].startswith("zil_")
    }
    return tuple(
        st[k]
        for k in ("zil_itx_needcopy_count", "zil_itx_needcopy_bytes", "zil_itx_count")
    )


data = memoryview(open("/input", "rb").read())
if phase == "start":
    for i, k in enumerate(
        (
            "sqldb0-journal",
            "sqldb1-journal",
            "sqldb2-journal",
            "other",
            "partial",
            "prior",
        )
    ):
        with open(root + k, "wb") as f:
            f.write(data[i * 65536 : (i + 1) * 65536])
            f.flush()
            os.fsync(f.fileno())
    os.link(root + "other", root + "alias")
    sys.exit(0)
if phase == "verify":
    for k in os.listdir("/tmp/expected"):
        assert open("/tmp/expected/" + k, "rb").read() == open(root + k, "rb").read(), k
    assert os.stat(root + "alias").st_ino == os.stat(root + "other").st_ino
    print("VERIFIED after import", tag, sorted(os.listdir(root)), flush=True)
    sys.exit(0)
os.mkdir("/tmp/expected") if not os.path.exists("/tmp/expected") else None
fds = {}
ops = []
at = 0
for line in open("/writes.txt"):
    key, p, n, old = line.split()
    if not key.endswith("-journal"):
        continue
    p, n, old = map(int, (p, n, old))
    if key not in fds:
        fds[key] = os.open(root + key, os.O_RDWR)
    if old == 0:
        ops.append((fds[key], -1, None))
    ops.append((fds[key], p, data[at : at + n]))
    at += n


def sectors():
    return int(open("/sys/block/vda/stat").read().split()[6])


st = stats()
sec = sectors()
t0 = time.monotonic_ns()
for fd, p, chunk in ops:
    if p < 0:
        os.ftruncate(fd, 0)
    else:
        assert os.pwrite(fd, chunk, p) == len(chunk)
t1 = time.monotonic_ns()
for fd in fds.values():
    os.fsync(fd)
t2 = time.monotonic_ns()
print(
    "JOURNAL",
    tag,
    len(ops),
    round((t1 - t0) * 1e-6, 3),
    round((t2 - t0) * 1e-6, 3),
    (sectors() - sec) * 512,
    *(x - y for x, y in zip(stats(), st)),
    flush=True,
)
for fd in fds.values():
    os.close(fd)
a = os.open(root + "alias", os.O_RDWR)
b = os.open(root + "partial", os.O_RDWR)
c = os.open(root + "prior", os.O_RDWR)
os.pwrite(c, data[0:4096], 12288)
os.fsync(c)
os.pwrite(a, data[7000:13000], 1024)
os.pwrite(b, data[4096:12288], 0)
os.ftruncate(b, 6221)
os.pwrite(c, data[8192:16384], 0)
os.ftruncate(c, 0)
os.pwrite(c, data[3333:7777], 16384)
for fd in (a, b, c):
    os.fsync(fd)
    os.close(fd)
for k in os.listdir(root):
    with open("/tmp/expected/" + k, "wb") as f:
        f.write(open(root + k, "rb").read())
