from collections import defaultdict
from statistics import median

runs = defaultdict(list)
imports = 0
for row in open("journal.log"):
    v = row.split()
    if v[0] == "Linux":
        guest = v[-1]
    elif v[0] == "JOURNAL":
        runs[guest, "journal", v[1]].append([float(v[4]), int(v[5]), int(v[6])])
    elif v[0] == "REPLAY" and v[2] == "sync":
        runs[guest, "full", v[1]].append([float(v[5]), int(v[7])])
    elif v[0] == "VERIFIED":
        imports += 1


def result(i, kind, t):
    rows = runs[i, kind, t]
    assert len(rows) == (2 if kind == "journal" else 4)
    return [median(col) for col in zip(*rows)]


print("Linux x86-64   ashift=12   recordsize=128K   lz4   sync=standard")
print("Medians by guest. Bytes include writes to the virtual block device.")
print()
print("Rollback journals   21,785 writes   fsync   frozen pool")
print("        WR_NEED_COPY records         device bytes           elapsed ms")
for i in ("1", "2", "3"):
    a, b = [result(i, "journal", t) for t in ("stock", "prune")]
    print(
        f"{i:>2}      {a[2]:7,.0f} -> {b[2]:2,.0f}      {a[1]:11,.0f} -> {b[1]:7,.0f}      {a[0]:6.1f} -> {b[0]:5.1f}"
    )
print(
    f"{imports} of 12 imports verified byte for byte" if imports == 12 else "incomplete"
)
print()
print("Databases and journals   30,981 writes   sync(2)   bytes after pool sync")
print("                 device bytes              reduction          elapsed ms")
for i in ("1", "2", "3"):
    a, b = [result(i, "full", t) for t in ("stock", "prune")]
    print(
        f"{i:>2}      {a[1]:11,.0f} -> {b[1]:10,.0f}           {1 - b[1] / a[1]:5.1%}       {a[0]:6.1f} -> {b[0]:5.1f}"
    )
