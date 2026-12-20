import os, sys, time, random, ctypes, struct

tag = sys.argv[1]
root = "/mnt/archive"
os.mkdir(root)


def filename(i, n):
    t = ""
    while True:
        i, r = divmod(i, 62)
        t = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"[r] + t
        if not i:
            break
    return t.rjust(n, "_")


dirs = []
for i, row in enumerate(open("/scan.txt")):
    d = root + "/" + str(i)
    os.mkdir(d)
    files = [filename(j, int(n)) for j, n in enumerate(row.split())]
    for f in files:
        open(d + "/" + f, "xb").close()
    dirs.append((d, set(files)))


def verify():
    for d, want in dirs:
        ls = os.listdir(d)
        assert set(ls) == want and len(ls) == len(want)


def sample(op):
    t = time.monotonic_ns()
    cpu = time.process_time_ns()
    n = 0
    for d, _ in dirs:
        if op == "list":
            n += len(os.listdir(d))
        elif op == "walk":
            with os.scandir(d) as entries:
                n += sum(1 for e in entries if e.is_file(follow_symlinks=False))
        else:
            fd = os.open(d, os.O_RDONLY | os.O_DIRECTORY)
            os.close(fd)
            n += 1
    print(
        "SCAN",
        tag,
        op,
        n,
        round((time.monotonic_ns() - t) / 1e6, 2),
        round((time.process_time_ns() - cpu) / 1e6, 2),
        flush=True,
    )


os.sync()
if tag != "ext4":
    assert os.system("zpool sync spool") == 0
verify()
for _ in range(4):
    for op in ("list", "walk", "open"):
        sample(op)
verify()
# The old cookie must work on a different fd, and entries newly sorted
# after that cookie must be visible even after an earlier EOF.
libc = ctypes.CDLL(None, use_errno=True)
buf = ctypes.create_string_buffer(65536)


def batch(fd, size=65536):
    n = libc.syscall(217, fd, buf, size)
    assert n >= 0, (n, ctypes.get_errno())
    start = 0
    while start < n:
        ino, pos, length, ty = struct.unpack_from("QqHB", buf, start)
        name = buf[start + 19 : start + length].split(b"\0")[0].decode()
        if name not in (".", ".."):
            yield (name, pos)
        start += length


def entries(fd, size=65536):
    out = []
    while True:
        rows = list(batch(fd, size))
        out += rows
        if not rows:
            break
    return out


def readat(d, pos=0, size=65536):
    fd = os.open(d, os.O_DIRECTORY)
    os.lseek(fd, pos, 0)
    out = entries(fd, size)
    os.close(fd)
    return out


added = 0
for d, files in [(p, f) for p, f in dirs if len(f) == 1][:128]:
    fd = os.open(d, os.O_DIRECTORY)
    before = entries(fd)
    assert len(before) == 1 and not entries(fd)
    name, pos = before[0]
    open(d + "/extra", "xb").close()
    after = entries(fd)
    current = readat(d)
    assert {x[0] for x in current} == {name, "extra"}
    if tag != "ext4":
        assert after == readat(d, pos)
        assert after == current[current.index((name, pos)) + 1 :], (
            before,
            after,
            current,
        )
    added += len(after)
    os.rename(d + "/extra", d + "/renamed")
    assert {x[0] for x in readat(d)} == {name, "renamed"}
    if tag != "ext4":
        assert readat(d, pos) == readat(d)[readat(d).index((name, pos)) + 1 :]
    os.unlink(d + "/renamed")
    os.lseek(fd, 0, 0)
    rewind = entries(fd)
    assert [k for k, _ in rewind] == [name]
    if tag != "ext4":
        assert rewind == before
    os.close(fd)
d, want = max(dirs, key=lambda item: len(item[1]))
assert readat(d) == readat(d, 0, 512)
for j, (name, pos) in enumerate(readat(d)[::45]):
    assert readat(d, pos) == readat(d)[45 * j + 1 :]
verify()
print("VERIFIED", tag, len(dirs), sum(len(s) for d, s in dirs), added, flush=True)
if tag != "ext4":
    root = "/tracefs/"
    names = "zfs_readdir zap_cursor_retrieve zap_cursor_init_by_dnode_impl zap_cursor_init_impl zap_cursor_init zap_cursor_init_serialized zap_cursor_serialize zap_cursor_advance zap_cursor_fini dnode_hold dnode_rele dmu_prefetch_dnode zap_lock_by_dnode zap_unlock dmu_buf_hold_by_dnode sa_lookup kmem_alloc spl_kmem_alloc zap_attribute_long_alloc zap_attribute_free zfs_btree_find dbuf_read dbuf_hold_impl arc_read dbuf_create dbuf_destroy mzap_open fzap_cursor_retrieve decode_embedded_bp_compressed zio_read arc_released arc_buf_destroy arc_read_done zfs_enter_verify_zp".split()
    available = set(l.split()[0] for l in open(root + "available_filter_functions"))
    with open(root + "set_ftrace_filter", "w") as out:
        for k in names:
            if k in available:
                print(k, file=out)
    open(root + "function_profile_enabled", "w").write("1")
    for d, files in dirs:
        os.listdir(d)
    open(root + "function_profile_enabled", "w").write("0")
    for k in os.listdir(root + "trace_stat"):
        if k.startswith("function"):
            print(open(root + "trace_stat/" + k).read())
    open(root + "set_ftrace_filter", "w").close()
