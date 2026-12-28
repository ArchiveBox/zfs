import os, sys, time

name = sys.argv[1]
data = memoryview(open("/input", "rb").read())
assert len(data) == 48 << 20


def drain():
    if name == "ext4":
        os.sync()
    else:
        assert os.system("zpool sync spool") == 0


def counts():
    disk = int(open("/sys/block/vda/stat").read().split()[6]) * 512
    zil = {}
    if name != "ext4":
        for row in open("/proc/spl/kstat/zfs/zil"):
            parts = row.split()
            if parts and parts[0].startswith("zil_itx"):
                zil[parts[0]] = int(parts[-1])
    return disk, zil


def run(bs, batch):
    drain()
    path = "/mnt/128K/journal"
    written, z = counts()
    now = time.monotonic_ns
    begin = now()
    cpu = time.process_time_ns()
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_APPEND | os.O_WRONLY, 0o600)
    flush = 0
    for start in range(0, len(data), batch):
        for off in range(start, start + batch, bs):
            assert os.write(fd, data[off : off + bs]) == bs
        t = now()
        os.fsync(fd)
        flush += now() - t
    os.close(fd)
    end = now()
    cpu = time.process_time_ns() - cpu
    submitted, _ = counts()
    drain()
    finish = now()
    total, z2 = counts()
    print(
        "JOURNAL",
        name,
        bs,
        batch,
        *(round(n / 1e6, 3) for n in (end - begin, flush, cpu, finish - begin)),
        submitted - written,
        total - written,
        {k: z2[k] - v for k, v in z.items() if z2[k] != v},
        flush=True,
    )
    assert open(path, "rb").read() == data
    os.unlink(path)


for i in range(3):
    for bs in [256, 512, 1024, 8192] if i % 2 == 0 else [8192, 1024, 512, 256]:
        run(bs, 4 << 20)
print("VERIFIED", name, flush=True)
