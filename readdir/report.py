from statistics import median
from collections import defaultdict

print("Linux x86-64     12,000 directories     23,844 entries     warm cache")
print("Median ms over 8 scans per filesystem and guest. Speedup vs stock ZFS.")
for log, label in (
    ("readdir.log", "Fixed padding"),
    ("random.log", "Random hex padding"),
):
    runs = defaultdict(list)
    verified = finished = 0
    for row in open(log):
        v = row.split()
        if v[0] == "Linux":
            i = v[-1]
        elif v[0] == "VERIFIED":
            assert v[2:4] == ["12000", "23844"]
            verified += 1
        elif v[0] == "FINISHED":
            finished += 1
        elif v[0] == "SCAN":
            _, tag, op, n, t, cpu = v
            assert n == ("12000" if op == "open" else "23844")
            runs[i, op, tag].append(float(t))
    assert finished == 3 and verified == 18
    print()
    print(f"{label:<20}       stock      patched       ext4     speedup")
    for op in ("list", "walk"):
        for i in "123":
            data = [runs[i, op, t] for t in ("stock", "eof", "ext4")]
            assert all(len(r) == 8 for r in data)
            a, b, c = map(median, data)
            name = "listdir" if op == "list" else "scandir + is_file"
            print(
                f"{i}  {name:<18}    {a:7.2f}      {b:7.2f}    {c:7.2f}       {a / b:.2f}x"
            )
