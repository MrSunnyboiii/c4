# Original research objectives

Discover, prove, implement and benchmark new mathematical reductions for the
exact Connect Four solver, not just faster instructions. Ask why a subtree
needs searching at all. Target 10x-100x fewer positions on hard instances, not
a quota; publish smaller results, costs, regressions and failures honestly.

1. Audit master, experiments (including rejected branches and PRs), optimizer
   guidance, tests, certificates and benchmarks. Do not duplicate existing rules.
2. Generate independently solved small games and larger suffixes. Mine structural
   features, move values, threats, gravity, parity, forced paths and dependencies.
   Develop at least five specific original hypotheses; falsify and minimize.
3. Prioritize equivalence of future games (not merely outcomes), move dominance,
   conditional threat covers and generalized pairing. Investigate decomposition,
   tempo, convergence, strong distance bounds, dimension families and alternative
   exact algorithms. Study Allis where accessible. Seek general theorems.
4. Iterate discovery, falsification, proof, implementation, evaluation and
   generalization. No learned or speculative pruning. Distinguish exact scores,
   bounds, outcomes, equivalent moves and certified optimal moves. Preserve
   gravity, alternation, early wins, distance, cancellation, TT and public API.
5. Validate individual applications against independent minimax, all reachable
   4x4 states, complete manageable subtrees, random, adversarial, mirrored and
   large (including 128-bit) positions. Keep candidates isolated/off by default.
6. Compare latest master, existing pairing, independent rules and combinations
   with interleaved repetitions and equal budgets on 4x8/10, 5x5/6/8, 6x6,
   7x5/6, 8x5/6, 9x5 and feasible extras. Include empty, opening, midgame,
   endgame and unseen roots. Report nodes, time, throughput, memory, TT, cutoffs,
   rule cost/success, initialization and timeouts. Separate cold/warm, discovery/
   holdout, native/WASM and worker counts. Prioritize one worker until race-free.
7. Publish proofs, raw data, counterexamples, reproducible drivers, assessment
   by dimension, recommendations and open questions in a research PR.

## Persistence contract

At session start read RESEARCH_STATE and all notes here, check branch/log and
verify existing artifacts before continuing the highest unfinished item.
Record each discovery and failure immediately, commit/push milestones, write
partial experiment data in resumable units and never count unfinished work as
solved. No dependence on a final cleanup or on future conversation history.
