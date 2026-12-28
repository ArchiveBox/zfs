from ast import literal_eval
from collections import defaultdict
from pathlib import Path
from statistics import median

print("48 MiB appended with write(2) and fsync(2) every 4 MiB   sync=standard")
print("128 KiB records, LZ4, ashift=12, KVM / virtio     Median of 6 per build")
print("              through close (ms)     through pool sync (ms)   disk MiB")
print("       bytes   before   after   change     before    after   before  after")
for run in range(1, 4):
    rows = defaultdict(list)
    lines = Path(f"batch{run}.log").read_text().splitlines()
    assert "FINISHED" in lines
    assert sum(line.startswith("READBACK ") for line in lines) == 4
    for line in lines:
        if not line.startswith("JOURNAL "):
            continue
        _, tag, n, batch, close, flush, cpu, sync, issued, written, stats = line.split(
            maxsplit=10
        )
        assert int(batch) == 4 << 20
        count = literal_eval(stats).get("zil_itx_needcopy_count", 0)
        rows[tag, int(n)].append(
            (float(close), float(sync), int(written) / 2**20, count)
        )
    for n in [256, 512, 1024, 8192]:
        a, b = (rows[tag, n] for tag in ["txn-base", "txn-zil"])
        assert len(a) == len(b) == 6
        t, s, w, c = map(median, zip(*a))
        v, u, x, k = map(median, zip(*b))
        print(
            f"run {run} {n:6} {t:8.1f} {v:7.1f} {v / t - 1:+7.1%} {s:10.1f} {u:8.1f} {w:8.1f} {x:6.1f}"
        )
    print()
for build in ["base", "zil", "debug"]:
    log = Path(f"replay-{build}.log").read_text().splitlines()
    assert "FINISHED" in log and "FSYNC_DONE" in log
    assert sum(s.startswith("MATCH read ") for s in log) == 8
print("After guest reset and stock replay all 8 files matched on all 3 builds.")
