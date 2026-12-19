from collections import defaultdict
from statistics import median
import sys

def size(n):
    if n >= 1048576:
        return f"{n//1048576} MiB"
    return f"{n//1024} KiB" if n>=1024 else f"{n} B"

data = defaultdict(list)
print("OpenZFS on Linux arm64  |  macOS host  |  LZ4  |  sync=standard")
print("ArchiveBox source archive  |  file vdev, ashift=12, 1.5 GiB ARC")
if sys.argv[1] == "append":
    print("48 MiB in files sized to one record, median through zpool sync")
    print("Pre-sized files use ftruncate on the baseline before writing.\n")
    for line in open("repeat.log"):
        build, record, bs, elapsed, cpu, total, written = line.split()
        data[int(record),int(bs),build].append(float(total))
    print(f"{'record':>10} {'write':>9} {'runs':>6} {'7f96280':>12} {'bf6c71c':>12} {'speedup':>10} {'pre-sized':>13}")
    for record,bs in sorted(set((r,b) for r,b,_ in data)):
        a,b,c = (data[record,bs,v] for v in ["baseline","zfs-write-growth","presized"])
        assert len(a)==len(b)==len(c)==8
        print(f"{size(record):>10} {size(bs):>9} {len(a):6} {median(a):9.2f} ms {median(b):9.2f} ms {median(a)/median(b):9.2f}x {median(c):10.2f} ms")
elif sys.argv[1] == "overwrite":
    print("32 MiB buffered overwrites, 128 KiB records, median dd elapsed time")
    print("Four module loads per build, two sets of four warm writes per load\n")
    for line in open("overwrite.log"):
        build,path,bs,index,elapsed,system = line.split()
        if int(index)>0:
            data[int(bs),build].append(float(elapsed))
    print(f"{'write':>10} {'runs':>7} {'7f96280':>14} {'6828d83':>14} {'speedup':>12}")
    for bs in sorted(set(b for b,_ in data)):
        a,b = (data[bs,v] for v in ["baseline","dmu-tx-write"])
        assert len(a)==len(b)==32
        print(f"{size(bs):>10} {len(a):7} {median(a):11.2f} ms {median(b):11.2f} ms {median(a)/median(b):11.2f}x")
