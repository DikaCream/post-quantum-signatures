"""Regenerate src/<name>.sol (C13 shape, gen.py) and src/<base>Opt.sol (C7 shape, gen2.py) for every spec."""
import json, gen, gen2
for s in json.load(open('specs.json')):
    n = s['name']; L = [tuple(x) for x in s['layers']]; base = n[:-3] if n.endswith('Gen') else n
    open(f'src/{n}.sol', 'w').write(gen.gen(n, s['K'], s['A'], s['Z'], L))
    open(f'src/{base}Opt.sol', 'w').write(gen2.gen(base + 'Opt', s['K'], s['A'], s['Z'], L))
