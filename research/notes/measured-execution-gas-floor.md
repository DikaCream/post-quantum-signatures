# Measured verifier execution moves the SPHINCS- EIP-7623 gas floor onto the byte floor

Non-formal research note. Defensive, quantitative: it measures the EVM gas of verifiers for this track's credited FORS+C / WOTS+C witnesses and compares it with the calibrated proxy that every credited gas result uses. It claims nothing about security.

## 1. Question

Every credited gas result here (the q_s = 2^16 floor 134,547 of PR 156 with its PR 142 witness, the q_s = 2^20 floor 153,705 of PR 157, the pinned 135,191 / 153,920 witnesses of PRs 166/162, the mixed-layer 152,725 set of PR 201, and the PR 135 note "the byte-optimal point is not the gas-optimal point") evaluates

`gas = max(40*B, 16*B + round(36117.58 + 194.204*ops))`

where the second term is the study's calibrated proxy (`costs.sage` `estimate_contract_verify_gas`, "fitting a coarse operation proxy to measured verifier gas"), not executed code. Does the ranking survive when the proxy is replaced by the execution gas of an actual verifier?

## 2. Method

- **Verifiers.** A generator emits one Yul verifier per parameter set `(k, a, z, layers (u, w, l, S))` in two code shapes copied from upstream `nconsigny/SPHINCs-@61b63f1`: the shape of `SPHINCs-C13Asm.sol` and the loop-optimized shape of `SPHINCs-C7Asm.sol`. The hashing, the FIPS 205 32-byte ADRS and the signature layout are the upstream ones, with `z >= a` forced-zero bits and per-layer heights.
  - Upstream has no verifier for a radix that is not a power of two. For `w` in {6, 7, 18, 20}, the digits are the little-endian base-`w` digits of the top 128 bits of the WOTS+C digest (`w^l >= 2^128` holds in every case), extracted with `MOD`/`DIV`.
  - The C7-shape verifier sums the digits inside the chain loop and checks the target sum once, after the loop. It accepts exactly the same signatures.
- **Validation against upstream.**
  - Upstream `SphincsC7Asm` and `SphincsC13Asm`, unmodified, accept the same signatures as the generated verifiers.
  - Measured execution gas, upstream vs generated: C7 95,803 vs 96,219 (+0.43%); C13 106,672 vs 106,123 (C13 shape, −0.51%).
  - These match upstream's own README figures (C7 "96 K", C13 "105 K").
- **Signatures.** The top hypertree layer is genuine: all `2^u` WOTS+C keys are generated, so `pkRoot` is fixed before hashing. FORS and lower-layer values are random field elements. `R` and each layer counter are ground until the forced-zero bits vanish and the digit sum equals `S`.
  - `verify` returns true. Execution gas depends only on lengths, digits and indices. Two fresh signatures each for the 3,044 B and 3,348 B sets gave identical execution gas (68,033 and 60,987).
- **Measurement.** Solc 0.8.30, via-IR, optimizer 200 (upstream's profile), on `anvil --hardfork prague`, where EIP-7623 is active.
  - One real `verify` transaction per set. `exec` comes from the step trace and `tx` is the receipt's `gasUsed`.
  - Every row satisfies `tx = 21000 + max(4*tokens + exec, 10*tokens)` exactly, with tokens counted over the full ABI calldata.

## 3. Results

`B` is signature bytes. `ops` is the raw count used by the proxy (credited "H+1"). "track gas" is the track's normalization, `max(40B, 16B + exec)` over signature bytes only. `tx` is a real Prague transaction, including 21,000 and about 188 bytes of ABI overhead.

| set (d,u,k,a,z,w,l,S) | B | ops | proxy exec | exec C13-shape | exec C7-shape | proxy err | track gas (credited proxy) | track gas (C7 exec) | tx (C7-shape) |
|---|---|---|---|---|---|---|---|---|---|
| C7 upstream (2,12,8,16,16,8,43,151) | 3704 | 450 | 123,509 | 125,711 | 96,219 | −22.1% | 182,773 | 155,483 | 177,747 |
| C13 upstream (2,11,7,19,19,8,43,208) | 3688 | 335 | 101,176 | 106,123 | 80,778 | −20.2% | 160,184 | 147,520 F | 172,020 F |
| q16 G* witness (1,13,9,17,20,6,50,181) | 3348 | 231 | 80,979 | 77,747 | 60,987 | −24.7% | **134,547** | 133,920 F | 158,180 F |
| q16 pinned (1,14,9,17,17,6,50,180) | 3364 | 233 | 81,367 | 78,190 | 61,367 | −24.6% | 135,191 | 134,560 F | 159,160 F |
| q16 byte floor (1,13,9,17,20,18,31,375) | **3044** | 314 | 97,098 | 84,452 | 68,033 | −29.9% | 145,802 | **121,760 F** | **146,570 F** |
| q20 G* witness (2,13,8,15,19,7,46,199) | 3720 | 299 | 94,185 | 102,063 | 76,345 | −18.9% | **153,705** | 148,800 F | 173,450 F |
| q20 pinned (2,12,7,18,18,6,50,179) | 3848 | 287 | 91,854 | 102,856 | 76,392 | −16.8% | 153,920 | 153,920 F | 178,510 F |
| q20 mixed 152,725 (k8 a15 z20; [(12,7,46,200),(13,6,50,180)]) | 3768 | 290 | 92,437 | 101,832 | 75,875 | −17.9% | 152,725 | 150,720 F | 175,270 F |
| q20 uniform 3,256 B (2,11,8,16,20,20,30,423) | 3256 | 442 | 121,956 | 115,171 | 89,098 | −26.9% | 174,052 | 141,194 | 163,590 |
| q20 mixed 3,224 B (k8 a15 z20; [(12,20,30,410),(13,16,32,344)]) | **3224** | 440 | 121,567 | 114,591 | 88,884 | −26.9% | 173,151 | **140,468** | **162,828** |

`F` means the EIP-7623 calldata floor binds. Layers are listed bottom first. The `tx` figures vary by a few hundred gas with the number of zero bytes in a sample: three 3,044 B samples gave 146,570, 146,600 and 146,330.

## 4. Findings

**(A) At q_s = 2^16, the gas floor with measured execution equals 40·N\* = 121,760, and the byte-floor witness attains it.** Take the box of the credited floors: uniform layers, compressed `(k−1)`-tree × `2^−z` predicate, `≤ 10^7` signer hashes and `≤ 450` verifier hashes.
- **Lower bound.** Every set pays at least `40B` in the track formula, whatever its execution cost. The credited byte floor (PR 183/187) gives `B ≥ 3,044`, so `gas ≥ 121,760` for every implementation.
- **Upper bound.** The 3,044 B witness, measured: `16·3,044 + 68,033 = 116,737 ≤ 121,760`, so its gas is the floor, 121,760.
- In this setting the byte-optimal point is also gas-optimal. It is 12,787 below the credited proxy floor of 134,547.
- The lower bound needs no measurement. The upper bound needs one: the measured `68,033`, which has 5,023 gas of slack against `24·3,044 = 73,056`.

**(B) At q_s = 2^20, measured gas is at most 140,468, while the credited proxy floor is 153,705.** The mixed 3,224 B set reaches 140,468, and the uniform 3,256 B set reaches 141,194. Both are execution-bound, so this is an upper bound only. The credited byte floor at 2^20 is not proved least for mixed layers, so I do not claim exactness here.

**(C) The ranking reverses in real transactions.**
- At 2^16, the credited G\* witness costs 158,180 in a Prague transaction. Because it is floor-bound, that cost is set by its calldata alone, so no implementation of it can go lower. The byte-floor witness costs 146,570 in the same setting, 11,610 less (−7.3%).
- At 2^20, the 3,224 B set costs 162,828 against 173,450 for the credited G\* witness (−10,622).
- Even with the unoptimized C13 shape, the 3,044 B witness has track gas `max(121,760, 48,704 + 84,452) = 133,156`. That is still below 134,547.

**(D) The proxy is not a stable predictor.**
- Against the C7 shape it overestimates execution by 16.8–29.9%, and the error is largest for the sets with radix 16, 18 or 20.
- Against the C13 shape its error ranges from −13.0% to +12.0%.
- One linear `ops` coefficient cannot rank sets whose costs differ only by a few hundred gas. The credited 2^16 gaps (134,547 / 135,191 / 136,356) are of that size, and so are the 2^20 gaps (152,725 / 153,705 / 153,920).

**(E) Under EIP-7976 the gas objective collapses to bytes under either estimate.** EIP-7976 (Glamsterdam) raises the floor to 64 gas per byte. It has been live on Sepolia since 2026-10-06; Hoodi is scheduled for 2026-12-15, and mainnet is not yet scheduled.
- The track-normalized gas becomes `max(64B, 16B + exec)`.
- With the proxy at its maximum of 451 ops, `16B + 123,704 ≤ 64B` for every `B ≥ 2,578`.
- So every Regime A set with at least 2,578 bytes, which includes every FORS+C set at 2^16 (`B ≥ 3,044`), has `gas = 64B`. G\* is then `64·N*`, which is 194,816 at 2^16.
- This part is arithmetic on credited results and does not depend on my measurements. It ignores other Glamsterdam repricings.

## 5. What this does and does not show

- The credited Lean theorems remain correct statements about the proxy. This note shows that the proxy's conclusion about which point is gas-optimal does not hold for executed verifiers in upstream's own code shape.
- Measured gas belongs to these implementations. A cheaper verifier can only lower the upper bounds in (A)–(C). The lower bound in (A) holds for every implementation.
- The upper bound in (A) holds for the C7-shaped implementation at solc 0.8.30. If a different compiler or EVM revision made `exec` exceed 73,056, (A) would become a bound instead of an equality.
- The radix-6/7/18/20 digit encoding is my own choice, since upstream has no such verifier. Another encoding would change `exec` by the cost of digit extraction (a few thousand gas at most here) and would not change the hash count.
- This is not a security result. The signatures exercise the verifier; they are not produced by a full upstream signer.
- PORS+FP sets, for example the 2,920 B witness, are out of scope here. Under the same lower-bound argument they would be candidates for an even lower measured floor if their execution is at most `24B`.

## 6. Evidence and reproduction

The numbers above are the complete measured data. Section 3 can be recomputed from `B`, the calldata length (`164 + B`, with `B` rounded up to a multiple of 32), the zero-byte count and `exec`, using the EIP-7623 formula. Each row's zero count: 124/134/126/136/129/129/131/111/113/116 in table order.

The full harness is supplementary. It contains the generator for both shapes, the signer, the anvil measurement with exact-formula assertions, the signatures used, the raw `results.json`, and unmodified upstream C7/C13 copies for the cross-check. It is at commit `c75e02b473660aa52b136f03a45b420129e80f14` on branch `measured-gas-harness` of `DikaCream/post-quantum-signatures`. The core per-layer WOTS loop of the C7 shape for a radix that is not a power of two is:

```
d := shr(128, keccak256(0x00, 0x80))            // seed ‖ wotsAdrs ‖ node ‖ count
for { } lt(sigPtr, countPtr) { sigPtr := add(sigPtr, 16) } {
  let digit := mod(d, W)  d := div(d, W)  digitSum := add(digitSum, digit)
  mstore(0x40, and(calldataload(sigPtr), N_MASK))
  for { let adrs := or(wotsAdrs, digit) } lt(adrs, or(wotsAdrs, sub(W, 1))) { adrs := add(adrs, 1) } {
    mstore(0x20, adrs)  mstore(0x40, and(keccak256(0x00, 0x60), N_MASK)) }
  mstore(outPtr, mload(0x40))  outPtr := add(outPtr, 0x20)  wotsAdrs := add(wotsAdrs, 0x100000000) }
if iszero(eq(digitSum, S)) { mstore(0x00, 0) return(0x00, 0x20) }
```

The parameter tuples and the proxy values are those of the credited records. Every proxy value in the table reproduces the credited gas field exactly.
