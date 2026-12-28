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
    before = sectors()
    start = time.monotonic_ns()
    cpu = time.process_time_ns()
    for path, (p, n) in zip(paths, ranges):
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_APPEND | os.O_WRONLY, 0o600)
        if kind == "writev":
            # Retain each 1 KiB slice, but present the slices to the kernel
            # together when all of the file is already available.
            parts = [data[off : min(off + bs, p + n)] for off in range(p, p + n, bs)]
            for i in range(0, len(parts), 1024):
                assert os.writev(fd, parts[i : i + 1024]) == min(1024 * bs, n - i * bs)
        elif kind == "whole":
            assert os.write(fd, data[p : p + n]) == n
        else:
            for off in range(p, p + n, bs):
                span = data[off : min(off + bs, p + n)]
                assert os.write(fd, span) == len(span)
        os.close(fd)
    write = time.monotonic_ns()
    cpu = time.process_time_ns() - cpu
    # The guest has one writable disk. Use the same syscall and device counter for both filesystems.
    # Include the TXG sync when the dataset uses sync=disabled.
    drain()
    end = time.monotonic_ns()
    delta = sectors() - before
    written = sectors() - before
    assert delta > 0
    stats = [os.stat(path) for path in paths]
    print(
        "LAYOUT",
        name,
        kind,
        bs,
        sum(st.st_blocks for st in stats) * 512,
        sum(st.st_blksize for st in stats),
        flush=True,
    )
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
        flush=True,
    )


def drain():
    if name == "ext4":
        os.sync()
    else:
        assert os.system("zpool sync spool") == 0


ops = [("separate", 1024), ("writev", 1024), ("separate", 8192), ("separate", 512)]
for trial in range(4):
    for kind, bs in ops if trial % 2 == 0 else reversed(ops):
        run(kind, "128K", bs, actual)
drain()
print("VERIFIED", name, flush=True)
