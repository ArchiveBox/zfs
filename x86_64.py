from collections import defaultdict
from statistics import median

# The logs contain one group per independent run, in the same order for
# each workload. Keep the medians separate because CPU and storage varied.
# RESULT fields after the write size are wall ms before sync, process CPU
# ms, elapsed ms through sync, and bytes written. The last field measures
# completed pool TXGs for zpool sync and guest device sectors for sync(2).
# The latter can exclude later TXG writes after an intent log commit.


def results(path):
    for group in open(path).read().split("FINISHED\n"):
        if not group.strip():
            continue
        samples = defaultdict(list)
        for line in group.splitlines():
            fields = line.split()
            if fields[0] == "RESULT":
                _, build, test, record, size, write, cpu, total, written = fields
                samples[test, record, int(size), build].append(float(total))
            elif fields[0] == "WARM":
                _, build, size, index, total = fields
                samples["warm", "128K", int(size), build].append(float(total))
            elif fields[0] == "TIME":
                _, build, rnd, size, index, total, system, user = fields
                samples["wall", int(size), build].append(float(total))
                samples["system", int(size), build].append(float(system))
        yield samples


print("Linux x86_64, 2 vCPUs, virtio, LZ4, ashift=12, sync=standard")
for path in ("x86_64.log", "sync.log", "mixed.log"):
    runs = list(results(path))
    if path == "sync.log":
        # Repeated the third comparison twice after wide variation in elapsed time.
        # Include every sample, including the initial run.
        assert len(runs) == 5
        for repeat in runs[3:]:
            for key, values in repeat.items():
                runs[2][key].extend(values)
        runs = runs[:3]
    assert len(runs) == (1 if path == "mixed.log" else 3)
    end = "zpool sync (warm passes exclude sync)" if path == "x86_64.log" else "sync(2)"
    print(f"\n{path}  Median ms through {end}")
    for test, rec, size in sorted({key[:3] for key in runs[0]}):
        print(f"{test:10} {rec:>4} {size:6} B")
        other, sha = ("tx", "6828d83") if test in ("warm", "overwrite") else ("growth", "bf6c71c")
        for run in runs:
            a, b = (run[test, rec, size, build] for build in ("baseline", other))
            assert len(a) == len(b)
            extra = run.get((test, rec, size, "ext4"))
            desc = f"  ext4 {median(extra):8.2f}" if extra else ""
            print(f" n={len(a):2}  7f96280 {median(a):8.2f}  {sha} {median(b):8.2f}"
                  f"  {median(a) / median(b):5.2f}x{desc}")
print("\nWarm overwrite, median ms, 32 MiB file, 128 KiB records")
for run in results("warm.log"):
    for metric, size in sorted({key[:2] for key in run}):
        a, b = (run[metric, size, build] for build in ("baseline", "tx"))
        assert len(a) == len(b) == 96
        print(f"{metric:7} {size:6} B  7f96280 {median(a):8.2f}  6828d83 {median(b):8.2f}"
              f"  {median(a) / median(b):5.2f}x")
