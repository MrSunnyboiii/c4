# Priorities

1. **Five columns, uniform odd upper bound.** [Finite 5x7](frontier.md)
   is closed, including x and xx. J lifts either parity separately.
   K handles all columns through row 7 but not row 8; only dropping
   tail checks passed the 5x9 special case. Expose the first skipped AB
   pair as a state transition before a later B token. Check whether the
   apparent tail assignments can actually be reached. Do not repeat
   earlier synthesis. Require a coordinate verifier for lifts.
2. **Other half of the even ladder.** On 5x8 start with center or edge
   (not the known losing inner opening). Determine which forced high
   answers block the lower proof. Use the same independently verified
   relaxation. Do not infer outcomes from 5x6 and 5x8.
3. **Cheaper wide-board proofs.** Profile early bracket rejections and
   restrict attempts to positions where several attack lines are already
   shadowed. Compare tips + debt alone against pair, no_follow and all
   on fresh 7x6/8x6/9x5 openings. Preserve existing timeouts.
4. **Stronger quotients.** Try cheap refinement by per-depth, per-color
   incidence before exact chain permutation. Compare with *actual hash
   requests* and verify complete keys, not fingerprints. Test whether
   bank-pair intervals can close null windows across different roots.
5. **Separate production review.** Check the four-column shortcut only
   on the proven histories, including score/move, books and cancellation
   semantics. No generalized board lookup. Require native and WASM
   timings; do not use parallel timings to claim safety.
