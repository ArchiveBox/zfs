from statistics import median
from collections import defaultdict

data = defaultdict(list)
verified = finished = 0
for row in open("combined.log"):
    v = row.split()
    if v[0] == "Linux":
        guest = v[-1]
    if v[0] == "RESULT":
        key = " ".join(v[2:5])
        data[guest, key, v[1]].append(
            [float(v[5]), float(v[6]), float(v[7]), int(v[9]) / 1e6]
        )
    if v[0] == "REPLAY":
        data[guest, "Chrome", v[1]].append(
            [float(v[4]), None, float(v[5]), int(v[7]) / 1e6]
        )
    if v[0] == "VERIFIED":
        verified += 1
    if v[0] == "FINISHED":
        finished += 1
assert verified == finished * 6 == 18
print("Four trials per guest. Elapsed ms through sync(2), guest MB after drain.")
for guest in "123":
    print(
        f"\nGuest {guest}                 stock ZFS      combined        ext4       speedup"
    )
    for key in dict.fromkeys(k for _, k, _ in data):
        line = []
        for t in ("stock", "combined", "ext4"):
            samples = data[guest, key, t]
            assert len(samples) == 4
            line.append([median(x[col] for x in samples) for col in (2, 3)])
        print(
            f"{key:18}   "
            + "  ".join(f"{ms:6.1f} {mb:5.2f}" for ms, mb in line)
            + f"       {line[0][0] / line[1][0]:.2f}x"
        )
