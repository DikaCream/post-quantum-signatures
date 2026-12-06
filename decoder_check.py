"""Exact grinding cost of the unbiased decoder (PR 152) versus the credited ideal ceil(w^l/count).
count(w,l,S) = number of words in [0,w)^l with digit sum S (exact DP). Decoder: accept d < P*M
(M = w^l, P = floor(2^256/M)), word = d mod M; each word has exactly P preimages, so an accepted
word is exactly uniform on all M words and one attempt succeeds with probability count*P/2^256."""
import json
from fractions import Fraction
from math import ceil
def count(w, l, S):
    f = [1]
    for _ in range(l):
        g = [0] * (len(f) + w - 1)
        for i, v in enumerate(f):
            if v:
                for d in range(w): g[i + d] += v
        f = g
    return f[S] if S < len(f) else 0
rows = []
seen = set()
for s in json.load(open('specs.json')):
    for (u, w, l, S) in s['layers']:
        if (w, l, S) in seen: continue
        seen.add((w, l, S)); M = w ** l; c = count(w, l, S)
        ideal = ceil(Fraction(M, c))
        if w & (w - 1) == 0:
            mean = Fraction(M, c)  # low l*log2(w) bits: exactly uniform, no rejection
            P = None
        else:
            P = 2 ** 256 // M; mean = Fraction(2 ** 256, c * P)
        rows.append(dict(w=w, l=l, S=S, M_bits=M.bit_length(),
                         count=str(c), ideal_ceil=ideal, decoder_ceil=ceil(mean), reject_prob_upper=None if P is None else float(Fraction(2 ** 256 - P * M, 2 ** 256)),
                         excess_attempts=float(mean - Fraction(M, c))))
for r in rows: print(r)
json.dump(rows, open('decoder_check.json', 'w'), indent=1)
