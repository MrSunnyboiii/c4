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
