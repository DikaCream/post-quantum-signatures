# Measured EVM gas for SPHINCS- (FORS+C / WOTS+C) parameter sets

Supplementary harness for the post-quantum-signatures research note
`research/notes/measured-execution-gas-floor.md`.

- `gen.py`  — verifier generator in the code shape of upstream `SPHINCs-C13Asm.sol`.
- `gen2.py` — verifier generator in the code shape of upstream `SPHINCs-C7Asm.sol` (optimized loops).
- `signer.py` — builds signatures the generated verifiers (and upstream C7/C13) accept: genuine top
  layer, random field values elsewhere (the verifier's gas depends only on lengths, digits and indices).
- `measure.py` / `report.py` — deploy on a local `anvil --hardfork prague --steps-tracing --port 8547`,
  send one `verify` transaction per signature, read execution gas from the step trace and the
  receipt's `gasUsed`, and assert `gasUsed == 21000 + max(4*tokens + exec, 10*tokens)` (EIP-7623).
- `specs.json` — parameter sets; `results.json` / `results.md` — measured numbers; `sig_*.json` — signatures used.
- `src/UpC7.sol`, `src/UpC13.sol` — unmodified copies of upstream nconsigny/SPHINCs-@61b63f1 verifiers (MIT).

Reproduce: `forge build` (solc 0.8.30, via-IR, optimizer 200, evm prague), start anvil as above, `python3 report.py`.
