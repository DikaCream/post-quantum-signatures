"""Zero-byte variation: re-sign the four section-(C) witnesses under 4 extra deterministic tags and
measure the C7-shape verifier. Execution gas is identical across samples only up to digit/index
dependent chain lengths; calldata gas varies with the number of zero bytes."""
import json, subprocess
from measure import run
sp = {s['name']: s for s in json.load(open('specs.json'))}
out = {}
for n in ['Q16Bytes', 'Q16Floor', 'Q20Mix3224', 'Q20Floor']:
    rs = []
    for t in range(5):
        f = f'sig_{n}.json' if t == 0 else f'var_{n}_{t}.json'
        if t:
            s = dict(sp[n], tag=f'{n}/{t}')
            open(f, 'w').write(subprocess.run(['python3', 'signer.py', json.dumps(s)], capture_output=True, text=True, check=True).stdout)
        r = run(n + 'Opt', f); assert r['valid'] and r['tx_check']
        rs.append(dict(sig=f, exec=r['exec_gas'], tx=r['gasUsed'], zero=r['calldata_zero'], floor_binds=r['floor_binds']))
    out[n] = rs; print(n, [(x['exec'], x['tx'], x['zero']) for x in rs])
json.dump(out, open('variants.json', 'w'), indent=1)
