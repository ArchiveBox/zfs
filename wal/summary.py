"""Show the tradeoff between time and reads for the two experimental builds."""
from statistics import median
from report import combined, reverse

print("OpenZFS 879cb3865     PostgreSQL WAL offsets     16 MiB     8 KiB records")
print("Median ms through one fsync and guest MB read after draining the pool")
for data, builds, n in ((combined, ("stock", "prefetch", "ext4"), 8),
                        (reverse, ("stock", "narrow", "ext4"), 4)):
    print()
    print(f"{n} trials   VM      " + " ".join(f"{b:>10}    MB" for b in builds))
    for trace in ("wal", "small", "shuffle"):
        for guest in (1, 2, 3):
            cells = []
            for build in builds:
                samples = data[guest, trace, build]
                assert len(samples) == n
                elapsed = median(s[1] for s in samples)
                reads = median(s[3] for s in samples)
                cells.append(f"{elapsed:10.1f} {reads:5.2f}")
            print(f"{trace:10} {guest}       " + " ".join(cells))
