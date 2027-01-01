# Counterexamples

Use one digit per column, zero-based from the left. Stop histories at first win.

`discover.py` minimizes over **all** reachable 4x4 states in increasing
ply, then lexicographically (maximum ply for pairs). Machine-readable
fixtures in `discovery.json:shortest`; move values from independent minimax.

| Disproven shortcut | Witness | What fails |
|---|---|---|
| A implication alone | `001101` | 1 scores -2, 0 scores 0; B's goals matter. |
| B implication alone | `010101` | 1 scores 0, 0 wins immediately (+5). |
| Same bank parity implies same score | `00121212`, `0000121212` | Same active game, k=2 vs 0, +4 vs +3. Both win now. |

The opposite endpoint is also real: `01112223` and `0111132222`, same
active game, k=2 vs 0, both -1. Adding two idle cells can delay defeat by
two plies. A simulation that *always* spends both immediately is unsound.

Cheap C implementation pitfall: in `00011331` column 0 draws but column 2
scores -1. Testing B's lines through **i**, not the leftover **j** in good,
removed the only drawing move. Both color tests must inspect j without i.

`falsify.py` checks increasingly long 4x4 histories (minimum ply; fixtures
in [shortcuts.json](shortcuts.json)):

* D, **counting the reply to the winning drop**: `00010` falsely gives
  nonloss. Column 1 wins with +2. The earlier pairing research found the
  same board for a different shortcut. The corrected bracket test declines.
* F, **charging every promised four**: `131101` predicts at most -2 but
  every legal move scores -1. The promised horizontal and diagonal both
  need (0,3), zero-based. One unplayed pair can keep both incomplete.
  Disjoint packing gives the correct upper bound -1 here.

**I, testing a vertical one turn too early (5x7).** After `00100102`,
A plays `0`. Column 0 reads `ABBAAA.` bottom up. The absent seventh
stone cannot already be A: B can still pin it with `0` (`ABBAAAB`).
Neither move wins, checked by `pairing/oracle.py`. This is minimum ply
for this error from empty: A at row 3 needs at least three previous
drops, hence ply 5 or later; A at rows 4 and 5 takes until at least ply
9. This refutes the local immediate danger, not the final policy result.
Both builds decline this prefix, but I does so in one visit, I-causal
after 11,705. See [frontier](frontier.md).
