import os, random, sys, time

tag, mode = sys.argv[1:]
size = 16 << 20
data = memoryview(open("/input", "rb").read())
assert len(data) == size * 3
ranges = {}
for row in open("/offsets"):
    seg, pos, n = map(int, row.split())
    ranges.setdefault(seg, []).append((pos, n))
for items in ranges.values():
    assert items[0][0] == 0 and sum(n for p, n in items) == size
    assert all(x[0] + x[1] == y[0] for x, y in zip(items, items[1:]))
control = list(ranges[2])
random.Random(19).shuffle(control)
runs = {
    "wal": ranges[2],
    "small": ranges[3],
    "large": ranges[5],
    "aligned": [(p, 8192) for p in range(0, size, 8192)],
    "shuffle": control,
}


def drain():
    if tag == "ext4":
        os.sync()
    else:
        assert os.system("zpool sync spool") == 0


def io():
    v = open("/sys/block/vda/stat").read().split()
    return int(v[2]) * 512, int(v[6]) * 512


def snapshot():
    if tag == "ext4":
        return [0] * 3
    d = {
        t[0]: int(t[2])
        for row in open("/proc/spl/kstat/zfs/arcstats")
        if len(t := row.split()) == 3 and t[2].isdigit()
    }
    return [
        d[k] for k in ("demand_data_misses", "prefetch_data_misses", "demand_data_hits")
    ]


for trial in range(4):
    for key in runs if trial == 0 else reversed(runs):
        path = "/mnt/" + key + str(trial % 2)
        if mode == "seed":
            if trial >= 2:
                continue
            with open(path, "xb", buffering=0) as f:
                assert f.write(data[:size]) == size
            continue
        fd = os.open(path, os.O_RDWR)
        payload = data[
            size * (((trial % 2) ^ int(trial >= 2)) + 1) : size
            * (((trial % 2) ^ int(trial >= 2)) + 2)
        ]
        chunks = [(p, payload[p : p + n]) for p, n in runs[key]]
        drain()
        # Keep read misses from the initial partial overwrites out of the commit measurement.
        assert len(os.pread(fd, size, 0)) == size
        old = snapshot()
        r, w = io()
        cpu = time.process_time_ns()
        t = time.monotonic_ns()
        for pos, chunk in chunks:
            assert os.pwrite(fd, chunk, pos) == len(chunk)
        end = time.monotonic_ns()
        cpu = time.process_time_ns() - cpu
        os.fsync(fd)
        sync = time.monotonic_ns()
        drain()
        finish = time.monotonic_ns()
        r2, w2 = io()
        diff = [x - y for x, y in zip(snapshot(), old)]
        assert os.pread(fd, size + 1, 0) == payload
        os.close(fd)
        print("DRAIN", tag, key, trial, round((finish - t) / 1e6, 3), flush=True)
        print(
            "WAL",
            tag,
            key,
            trial,
            len(chunks),
            round((end - t) / 1e6, 3),
            round((sync - t) / 1e6, 3),
            round(cpu / 1e6, 3),
            r2 - r,
            w2 - w,
            *diff,
            flush=True,
        )
drain()
print("VERIFIED", tag, mode, flush=True)
