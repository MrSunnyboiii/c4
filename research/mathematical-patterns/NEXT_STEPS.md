# Priorities

1. **Which even openings lose?** [M](visible.md#even-bases) settles
   empty and edge openings. After `1` at even H >= 8 try a strict win
   policy for the second player. Start at height eight, splitting by
   second move. Reject exhausted leaves, mere seals and any win that
   requires a virtual token. If that fails, try a pair-debt proof of
   unavoidable eventual victory. Require independent replay. Do not
   extrapolate finite scores or infer an exact distance from a win.
   For center, L8/M8/L10/M10 declined: try selective exceptions to
   last-row follow, not the same searches.
2. **Odd ladder generalization.** [L](visible.md) closes the uniform
   odd upper bound from seven, without repeating K. Can some columns
   stay at seven while adjacent ones grow? Which two-drop histories
   admit other drawing replies? Do not infer a loss from a failed test.
3. **Cheaper wide-board proofs.** Profile early bracket rejections and
   restrict attempts to positions where several attack lines are already
   shadowed. Compare tips + debt alone against pair, no_follow and all
   on fresh 7x6/8x6/9x5 openings. Preserve existing timeouts.
4. **Stronger quotients.** Try cheap refinement by per-depth, per-color
   incidence before exact chain permutation. Compare with *actual hash
   requests* and verify complete keys, not fingerprints. Test whether
   bank-pair intervals can close null windows across different roots.
5. **Separate production review.** Check the four- and five-column
   shortcuts only on the proven histories, including score/move, books and cancellation
   semantics. No generalized board lookup. Require native and WASM
   timings; do not use parallel timings to claim safety.
