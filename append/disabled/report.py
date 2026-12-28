from collections import defaultdict
from pathlib import Path
from statistics import median

print("1,698 files, 128 KiB records, LZ4, sync=disabled")
print("Median ms through pool sync (sync(2) on ext4)")
for label, builds in [
    ("isolated", ["stock", "dec28-tnpatch"]),
    ("run", ["stock", "txn-base", "txn-zil", "ext4"]),
]:
    print(f"{label:10} bytes", *(f"{b:>14}" for b in builds))
    for n in range(1, 4):
        rows = defaultdict(list)
        data = Path(f"{label}{n}.log").read_text().splitlines()
        assert "FINISHED" in data
        for line in data:
            if not line.startswith("RESULT "):
                continue
            _, mod, op, record, bs, loop, cpu, elapsed, *_ = line.split()
            if op == "separate":
                rows[mod, int(bs)].append(float(elapsed))
        for bs in [512, 1024]:
            assert all(
                len(rows[b, bs])
                == (8 if label == "isolated" else 3 if b == "ext4" else 6)
                for b in builds
            )
            print(f"{n:10} {bs:5}", *(f"{median(rows[b, bs]):14.1f}" for b in builds))
