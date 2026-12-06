"""Build a signature that the generated verifier (gen.py) accepts, for gas measurement.

The top hypertree layer is a real XMSS-style tree: every one of its 2^u WOTS+C keys is
generated from random chain starts, so pkRoot is fixed before the message is hashed.
FORS secrets/paths and the lower layers' chain values and auth paths are pseudo-random field
elements (deterministic: keccak('pq-gas-v2/<name>' || counter), so runs are reproducible): the verifier cannot distinguish them from honestly derived ones, and its gas
depends only on lengths, digits and indices, never on field values. R is ground until
the Z forced-zero bits vanish; each layer's 32-bit counter is ground until the digit
sum equals S. Output: JSON with pkSeed, pkRoot, message, sig (hex).
"""
import os, sys, json
from multiprocessing import Pool
from Crypto.Hash import keccak

M128 = ((1 << 256) - 1) ^ ((1 << 128) - 1)

def kk(b):
    h = keccak.new(digest_bits=256); h.update(b); return int.from_bytes(h.digest(), 'big')
def w32(x): return x.to_bytes(32, 'big')
def th(seed, adrs, *ws): return kk(w32(seed) + w32(adrs) + b''.join(w32(x) for x in ws)) & M128
_ST = [b'', 0]
def seed_rng(tag): _ST[0] = tag.encode(); _ST[1] = 0
def rnd():  # deterministic: keccak(tag || counter), top 128 bits
    _ST[1] += 1; return kk(_ST[0] + _ST[1].to_bytes(8, 'big')) & M128
def is_pow2(x): return x & (x - 1) == 0

def digits(d, w, l):
    if is_pow2(w):
        lw = w.bit_length() - 1
        return [(d >> (i * lw)) & (w - 1) for i in range(l)]
    x = d % (w ** l); out = []
    for _ in range(l):
        out.append(x % w); x //= w
    return out

def accepted(d, w, l):
    # PR 152's unbiased one-draw decoder: accept d < floor(2^256/w^l)*w^l, decode d mod w^l.
    # Every one of the w^l words then has exactly floor(2^256/w^l) preimages.
    return is_pow2(w) or d < (2**256 // w**l) * w**l

def wots_adrs(L, tree, leaf): return (L << 224) | (tree << 128) | (leaf << 64)
def chain(seed, base, val, start, steps):
    for s in range(steps):
        val = th(seed, base | (start + s), val)
    return val
def wots_pk(seed, L, tree, leaf, ends):
    return th(seed, (L << 224) | (tree << 128) | (1 << 96) | (leaf << 64), *ends)

G = {}
def _leaf(args):
    seed, L, leaf, w, l, sks = args
    wa = wots_adrs(L, 0, leaf)
    ends = [chain(seed, wa | (i << 32), sks[i], 0, w - 1) for i in range(l)]
    return wots_pk(seed, L, 0, leaf, ends)

def node(seed, L, tree, h, idx, left, right):
    return th(seed, (L << 224) | (tree << 128) | (2 << 96) | (h << 32) | idx, left, right)

def grind_count(args):
    seed, adrs, cur, w, l, S, start, stride, limit = args
    pre = w32(seed) + w32(adrs) + w32(cur)
    c = start
    while c < limit:
        h = keccak.new(digest_bits=256); h.update(pre + w32(c)); d = int.from_bytes(h.digest(), 'big')
        if accepted(d, w, l) and sum(digits(d, w, l)) == S: return c
        c += stride
    return None

def grind_R(args):
    seed, root, msg, zoff, Z, start, n = args
    mask = (1 << Z) - 1
    for i in range(start, start + n):
        R = (kk(i.to_bytes(8, 'big') + b'R') & M128)
        d = kk(w32(seed) + w32(root) + w32(R) + w32(msg) + b'\xff' * 32)
        if (d >> zoff) & mask == 0: return (i, R, d)
    return None

def f16(x): return (x >> 128).to_bytes(16, 'big')

def sign(K, A, Z, layers, pool):
    seed = rnd(); msg = kk(_ST[0] + b'message')
    H = sum(u for u, *_ in layers)
    Lt = len(layers) - 1; ut, wt, lt, St = layers[-1]
    top_sks = [[rnd() for _ in range(lt)] for _ in range(1 << ut)]
    leaves = pool.map(_leaf, [(seed, Lt, j, wt, lt, top_sks[j]) for j in range(1 << ut)], chunksize=64)
    tree = [leaves]
    for h in range(1, ut + 1):
        prev = tree[-1]
        tree.append([node(seed, Lt, 0, h, j, prev[2 * j], prev[2 * j + 1]) for j in range(len(prev) // 2)])
    root = tree[-1][0]
    zoff = (K - 1) * A
    res = None; base = 0
    while res is None:
        n = 1 << 16
        hits = [r for r in pool.map(grind_R, [(seed, root, msg, zoff, Z, base + t * n, n) for t in range(8)]) if r]
        if hits: res = min(hits)  # smallest index i: deterministic
        base += 8 * n
    _, R, digest = res
    htIdx = (digest >> (zoff + Z)) & ((1 << H) - 1)
    u0 = layers[0][0]
    idxLeaf0, idxTree0 = htIdx & ((1 << u0) - 1), htIdx >> u0
    forsBase = (idxTree0 << 128) | (3 << 96) | (idxLeaf0 << 64)
    secrets = [rnd() for _ in range(K)]
    auth = []; roots = []
    for i in range(K - 1):
        t = (digest >> (i * A)) & ((1 << A) - 1)
        nd = th(seed, forsBase | (i << A) | t, secrets[i]); p = t
        for h in range(A):
            sib = rnd(); auth.append(sib); par = p >> 1
            ad = forsBase | ((h + 1) << 32) | (i << (A - 1 - h)) | par
            nd = th(seed, ad, *((nd, sib) if p & 1 == 0 else (sib, nd))); p = par
        roots.append(nd)
    roots.append(th(seed, forsBase | ((K - 1) << A), secrets[K - 1]))
    cur = th(seed, (idxTree0 << 128) | (4 << 96) | (idxLeaf0 << 64), *roots)
    sig = f16(R) + b''.join(f16(s) for s in secrets) + b''.join(f16(a) for a in auth)
    idxTree = htIdx
    for L, (u, w, l, S) in enumerate(layers):
        idxLeaf = idxTree & ((1 << u) - 1); idxTree >>= u
        wa = wots_adrs(L, idxTree, idxLeaf)
        cnt = None; start = 0; step = 8 * (1 << 18)
        while cnt is None:
            for c in pool.imap_unordered(grind_count, [(seed, wa, cur, w, l, S, start + t, 8, start + step) for t in range(8)]):
                if c is not None and (cnt is None or c < cnt): cnt = c
            start += step
        d = kk(w32(seed) + w32(wa) + w32(cur) + w32(cnt))
        dg = digits(d, w, l); assert accepted(d, w, l) and sum(dg) == S
        if L == Lt:
            sks = top_sks[idxLeaf]
            vals = [chain(seed, wa | (i << 32), sks[i], 0, dg[i]) for i in range(l)]
        else:
            vals = [rnd() for _ in range(l)]
        ends = [chain(seed, wa | (i << 32), vals[i], dg[i], w - 1 - dg[i]) for i in range(l)]
        nd = wots_pk(seed, L, idxTree, idxLeaf, ends)
        path = []; m = idxLeaf
        for h in range(u):
            sib = tree[h][m ^ 1] if L == Lt else rnd()
            path.append(sib); par = m >> 1
            nd = node(seed, L, idxTree, h + 1, par, *((nd, sib) if m & 1 == 0 else (sib, nd))); m = par
        if L == Lt: assert nd == root
        cur = nd
        sig += b''.join(f16(v) for v in vals) + cnt.to_bytes(4, 'big') + b''.join(f16(x) for x in path)
    return dict(pkSeed='0x%064x' % seed, pkRoot='0x%064x' % root, message='0x%064x' % msg, sig='0x' + sig.hex())

if __name__ == '__main__':
    spec = json.loads(sys.argv[1])
    seed_rng('pq-gas-v2/' + spec.get('tag', spec['name']))
    with Pool(8) as pool:
        out = sign(spec['K'], spec['A'], spec['Z'], [tuple(x) for x in spec['layers']], pool)
    out['spec'] = spec
    print(json.dumps(out))
