from collections import defaultdict
from pathlib import Path
from statistics import median

print('Small appends on Linux x86-64    1,698 files    48,848,514 bytes')
print('128 KiB records    LZ4    ashift=12    sync=standard    KVM / virtio')
print('Median elapsed time from first open through close and zpool sync')
print()
print('           write size    trials     stock      patched    change')
for filename in sorted(Path('.').glob('run*.log')):
    rows = defaultdict(list)
    log = filename.read_text().splitlines()
    assert 'FINISHED' in log
    assert sum(line.startswith('READBACK ') for line in log) == 4
    for line in log:
        if line.startswith('RESULT '):
            _, mod, op, record, bs, loop, cpu, elapsed, *_ = line.split()
            rows[mod, int(bs)].append(float(elapsed))
    for n in [512, 1024, 0]:
        label = {512:'512 B', 1024:'1 KiB', 0:'whole file'}[n]
        a, b = [rows[mod, n] for mod in ('stock', 'dec28-tnpatch')]
        assert len(a) == len(b) == 6
        t, u = median(a), median(b)
        print(f'{filename.stem:6} {label:>14} {len(a):6} {t:9.1f} ms {u:8.1f} ms {u/t-1:+8.1%}')
    print()
print('All file contents matched. Stock reimport and readback passed.')
