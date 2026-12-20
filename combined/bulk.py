import os, sys, time

name = sys.argv[1]
data = memoryview(open("/input", "rb").read())
actual = [tuple(map(int, row.split())) for row in open("/lengths")]
assert (
    len(data) == 48 << 20
    and len(actual) == 1698
    and sum(n for _, n in actual) == 48848514
)


def sectors():
    return int(open("/sys/block/vda/stat").read().split()[6])


def run(kind, rec, bs, ranges):
    paths = ["/mnt/" + rec + "/part" + str(i) for i in range(len(ranges))]
    drain()
    z0 = zil()
    before = sectors()
    start = time.monotonic_ns()
    cpu = time.process_time_ns()
    for path, (p, n) in zip(paths, ranges):
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_APPEND | os.O_WRONLY, 0o600)
        for off in range(p, p + n, bs):
            span = data[off : min(off + bs, p + n)]
            assert os.write(fd, span) == len(span)
        os.close(fd)
    write = time.monotonic_ns()
    cpu = time.process_time_ns() - cpu
    # The guest has one writable disk. Use the same syscall and device counter for both filesystems.
    if kind == "sync":
        os.sync()
    else:
        drain()
    end = time.monotonic_ns()
    delta = sectors() - before
    drain()
    written = sectors() - before
    assert delta > 0
    for path, (p, n) in zip(paths, ranges):
        with open(path, "rb") as f:
            assert f.read() == data[p : p + n]
        os.unlink(path)
    print(
        "RESULT",
        name,
        kind,
        rec,
        bs,
        *(round(x / 1e6, 3) for x in (write - start, cpu, end - start)),
        delta * 512,
        written * 512,
        *[b - a for a, b in zip(z0, zil())],
        flush=True,
    )


def drain():
    if name == "ext4":
        os.sync()
    else:
        assert os.system("zpool sync spool") == 0


def zil():
    vals = {
        v[0]: int(v[-1])
        for l in open("/proc/spl/kstat/zfs/zil")
        if (v := l.split()) and v[0].startswith("zil_")
    }
    return [
        vals[k]
        for k in [
            "zil_itx_needcopy_bytes",
            "zil_itx_needcopy_count",
            "zil_itx_indirect_bytes",
            "zil_itx_copied_bytes",
        ]
    ]


for trial in range(2):
    cases = [("sync", "1M"), ("pool", "1M"), ("pool", "128K"), ("sync", "128K")]
    if trial:
        cases.reverse()
    for mode, rec in cases:
        run(mode, rec, 8192, actual)
drain()
print("VERIFIED", name, flush=True)
