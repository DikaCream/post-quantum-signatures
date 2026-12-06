# Measured EVM gas for SPHINCS- (FORS+C / WOTS+C) parameter sets — v2

Supplementary harness for `research/notes/measured-execution-gas-floor.md` (post-quantum-signatures track).
Everything needed to check the note's numbers is also summarized inside the note itself.

v2 changes (after the PR 232 review): non-power-of-two WOTS+C radices now use PR 152's unbiased
one-draw decoder (`accept d < floor(2^256/w^l)*w^l`, word = `d mod w^l`), so every one of the `w^l`
words has exactly `floor(2^256/w^l)` preimages; signatures are deterministic; traces and zero-byte
variants are included.

- `gen.py` / `gen2.py` — verifier generators in the code shapes of upstream `SPHINCs-C13Asm.sol` / `SPHINCs-C7Asm.sol`.
- `build.py` — writes `src/<set>.sol` (C13 shape) and `src/<set>Opt.sol` (C7 shape) from `specs.json`.
- `signer.py` — deterministic test-vector signer (`keccak("pq-gas-v2/<name>" || counter)`); genuine top layer.
- `mini/sign1.py` — 1.8 KB standalone signer for the 3,044 B witness; reproduces `sig_Q16Bytes.json` byte for byte.
- `measure.py` / `report.py` — deploy on `anvil --hardfork prague --steps-tracing --port 8547`, one `verify` tx per signature,
  exec gas from the step trace, KECCAK256 count from the trace, and assert `gasUsed == 21000 + max(4z+16nz+exec, 10(z+4nz))`.
- `traces/*.jsonl.gz` — every step `[pc, op, gas, gasCost, depth]` of every measured transaction.
- `decoder_check.py` — exact word counts and grinding ceilings of the decoder vs the credited `ceil(w^l/count)`.
- `variants.py` — 5 deterministic signatures per section-(C) witness (zero-byte variation).
- `src/UpC7.sol`, `src/UpC13.sol` — unmodified copies of upstream nconsigny/SPHINCs-@61b63f1 (MIT).

Reproduce: `python3 build.py && forge build` (solc 0.8.30, via-IR, optimizer 200, evm prague), start anvil as above,
`./runsign.sh && python3 report.py && python3 variants.py && python3 decoder_check.py`.
