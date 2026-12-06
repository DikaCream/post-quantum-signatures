"""Run every witness through both generated code shapes (and upstream where it exists) on a
local anvil (Prague: EIP-7623 active) and write results.json + results.md."""
import json, gen
from measure import run
sp = json.load(open('specs.json'))
rows = []
for s in sp:
    n = s['name']; L = [tuple(x) for x in s['layers']]
    H = gen.raw_hashes(s['K'], s['A'], L); B = gen.sig_bytes(s['K'], s['A'], L)
    px = round(36117.58 + 194.204 * H)
    row = dict(name=n, label=s['label'], params=dict(K=s['K'], A=s['A'], Z=s['Z'], layers=L), bytes=B, ops=H,
               proxy_exec=px, proxy_gas=max(40 * B, 16 * B + px), credited_gas=s.get('model_gas'))
    base = n[:-3] if n.endswith('Gen') else n
    targets = [('c13shape', n), ('c7shape', base + 'Opt')]
    if n == 'C13Gen': targets.append(('upstream', 'UpC13=SphincsC13Asm'))
    if n == 'C7Gen': targets.append(('upstream', 'UpC7=SphincsC7Asm'))
    for tag, c in targets:
        r = run(c, f'sig_{n}.json')
        assert r['valid'] and r['status'] == '0x1' and r['tx_check'], (c, r)
        e = r['exec_gas']
        row[tag] = dict(contract=c, exec=e, keccak_ops=r['keccak_ops'], trace_steps=r['trace_steps'], tx_gas=r['gasUsed'], tx_floor_binds=r['floor_binds'],
                        calldata_bytes=r['calldata_bytes'], calldata_zero=r['calldata_zero'],
                        track_gas_measured=max(40 * B, 16 * B + e), track_floor_binds=40 * B >= 16 * B + e)
    rows.append(row)
json.dump(rows, open('results.json', 'w'), indent=1)
hdr = "| set | B | ops | proxy exec | exec C13-shape | exec C7-shape | exec upstream | track gas (proxy) | track gas (C7-shape exec) | binding term | tx gas C7-shape (Prague) |"
out = [hdr, "|" + "---|" * 11]
for r in rows:
    c7 = r['c7shape']
    out.append(f"| {r['name']} | {r['bytes']} | {r['ops']} | {r['proxy_exec']} | {r['c13shape']['exec']} | {c7['exec']} | {r.get('upstream',{}).get('exec','–')} | {r['proxy_gas']} | {c7['track_gas_measured']} | {'40B floor' if c7['track_floor_binds'] else '16B+exec'} | {c7['tx_gas']} ({'floor' if c7['tx_floor_binds'] else 'exec'}) |")
open('results.md', 'w').write("\n".join(out) + "\n")
print("\n".join(out))
