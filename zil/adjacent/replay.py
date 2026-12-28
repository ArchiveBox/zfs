import os, sys

src = open("/input", "rb").read()
phase = sys.argv[1]
if phase == "prime":
    with open("/mnt/before", "wb", buffering=0) as f:
        assert f.write(src[:4096]) == 4096
        os.fsync(f.fileno())
    sys.exit()


def write(fd, payload, n):
    for offset in range(0, len(payload), n):
        chunk = payload[offset : offset + n]
        assert os.write(fd, chunk) == len(chunk)


def check(i, n):
    path = "/mnt/file%d" % i
    base = src[i * 2**20 : i * 2**20 + 853409]
    suffix = src[2**21 : 2**21 + 42863]
    expected = base[:11719] + suffix + base[11719 + len(suffix) :]
    if phase == "write":
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        write(fd, base, n)
        os.fsync(fd)
        os.lseek(fd, 11719, 0)
        write(fd, suffix, 761)
        if i % 2:
            os.ftruncate(fd, 49153)
            os.lseek(fd, 0, 2)
            write(fd, suffix, 999)
        os.fsync(fd)
        os.close(fd)
    if i % 2:
        expected = expected[:49153] + suffix
    got = open(path, "rb").read()
    assert got == expected, (phase, i, len(got), len(expected))
    print("MATCH", phase, n, len(got), flush=True)


for i, n in enumerate([511, 512, 1001, 1024, 4096, 8192, 32767, 131071]):
    check(i, n)
assert open("/mnt/before", "rb").read() == src[:4096]
