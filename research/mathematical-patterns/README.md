# When a Connect Four search can be skipped

**Every 4-column board of height H >= 4 draws from empty, after any first
drop, and after answering that drop in the same column.** This closes
the even-height lower-bound gap in [the earlier work](../four/README.md).
It is a statement about these openings, not about arbitrary positions.
The proof uses small finite strategies, not extrapolation of minimax scores.

```sh
cd research/mathematical-patterns
python3 verify.py                     # replay all 18 strategies, no native solver
python3 verify.py --opening 1000000 3 # score 0, move 3, checks the height-8 base
```

The new observation is that the defender needs freedom to choose replies
near the floor, but can afford to follow directly above high attacks.
Beyond a fixed band, an attacker four would require an earlier defender
four just below. Extra pairs of high moves can then be removed from the
strategy simulation. The finite game retains gravity, real fallback moves
and control of the last move. [Proof G](proofs.md#g-pumping-the-ceiling-of-a-dynamic-policy) is constructive:
the size of the required evidence does not grow with H. The same argument
works with independent even increases of the four column heights from
the 7 or 8 base.

**Five columns:** [every empty 5xH draws for H >= 4](visible.md).
Open center at height 4, or either edge at any height >= 5. On every
odd H >= 5 **all** openings draw. At odd H >= 9 answer 0,1,2,3,4 respectively
with 0,2,2,2,4. These are verified drawing replies, not a claim that
they are unique. On **5x7**, empty, each opening
and each same-column response are draws. [Series 2](frontier.md)
includes a separately checkable finite defense (`python3 frontier.py
--finite-attack`) that does not rely on top-row defender wins. Its
upper bound does **not** extend automatically to taller odd boards.
[Theorem J](frontier.md#theorem-j-extend-either-parity-of-columns) proves
draws from empty and each opening if any even numbers of cells are
added independently to columns 0,2,4 **or** 1,3, not both sets at once.
At **even heights >= 8**, the new [edge-opening defense](visible.md#even-bases)
meets the existing second-player upper bound. Thus empty, either edge
opening and its same-column reply draw. This is not an all-openings
claim on even boards.
This research makes no claim of priority outside this repository.

## Other results

| Result | Preserves | Does not establish |
|---|---|---|
| Absorb redundant goals and rename gravity chains | Legal play and every move value under a bijection | Equality from a union of goal cells |
| Pool entirely irrelevant columns | All values; expand a pass into any bank column | Equality of labeled trees |
| Add two bank cells | WDL; decisive magnitude stays fixed or rises by one | An exact score from parity alone |
| Opposite implications on siblings | At least one equally good move remains | Strict inferiority of every omitted move |
| Conditional reply brackets and cross-direction races | An upper bound of zero | An exact draw |
| Disjoint debts among guaranteed lines | A stronger loss deadline | An exact termination date |

On 4x4, absorption, renaming and pooling reduce 35,223 reflected live goal
descriptions to **10,472**. The separate symbolic minimax solver uses
these descriptions directly. It is not a hash substitution in the native
table. See the [proofs](proofs.md), [prior art and counts](DISCOVERIES.md),
[hypothesis ledger](HYPOTHESES.md) and [minimum witnesses](COUNTEREXAMPLES.md).

## Evidence and recommendation

* [Dense independent minimax](dense.csv) covered **75,576,695** reachable
  boards over 4x4, 4x5, 5x4 and 5x5, including terminals. Every nonterminal
  was tested for the native bounds and ceiling comparisons, outside the
  search windows. 510,082 bounds improved on previous pair/cap assessments.
  These are opportunities, not recursive cutoffs.
* [Integrated checks](checks.jsonl) compared the combined driver against
  independent scores and optimal move membership on 546,787 cases, including
  all 4x4 positions and mirrored rectangular subtrees. Extra runs cover
  UBSan and the existing reply controls. [Finite policies](policies.jsonl)
  replayed 550,213 answers over 208,288 expanded positions summed across
  streams. The verifier checks every legal attack, not just optimal attacks.
* [Native comparison](BENCHMARKS.md): empty 4x10 drops from 5,190,103
  calls / 885.35 ms on master to 442,448 / 111.17 ms combining new and
  existing rules. Against the stronger existing reply control the gain is
  **40.7% fewer calls, 22.9% less time**. This search measurement does not
  use the all-height theorem as an opening lookup. On 24 held-out midgames
  and endings the combination saved 36.7% of calls over pairing but took
  17.46 vs 17.38 ms. Some roots got worse. No broad speedup follows.

* [Five-column measurements](BENCHMARKS.md#series-3-proof-based-opening-queries):
  empty 5x9 falls from 33,419,407 pairing calls to **zero** via the
  opt-in theorem check. This is an opening result, not a midgame speedup.
  Separately the two proof-search reductions save 23.2% of memo misses
  on three measured subtrees. [Replay all bounds](reproduction.md#all-height-five-column-theorem).

**Keep production unchanged.** Review the four- and five-column
opening theorems separately, gated to the exact histories proved.
For deeper play investigate the ceiling filter
and debt bound independently before enabling the general combination.
No new persistent table, change to cancellation, TT identity or move
validation is needed for C-F. Measurements are native, one worker only.

[Reproduction](reproduction.md) | [Negative results](FAILED_APPROACHES.md) |
[Open problems](NEXT_STEPS.md) | [Research handoff](RESEARCH_STATE.md)
