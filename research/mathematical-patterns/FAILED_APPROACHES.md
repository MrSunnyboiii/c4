# Failed approaches

* One-sided implication ignores the other color. Keep both (C).
* Treating neutral parity as an exact score confuses a fixed winning
  distance with a fixed number of holes left. Use B's interval instead.
* Exact permutation search compresses a DAG but pays for renaming at every
  edge. Use for discovery or small components, not a digest in the native TT.
* D-F implementation smoke test: empty 4x4 returned -2 instead of 0.
  The first implementation complemented the unmatched-endpoint mask, so
  tested precisely the wrong races. Fixed the polarity before evaluation.
  Empty boards are mandatory regression cases, not just timed fixtures.
* A fixed forced band chosen too low can fail even on a draw. The 4x6
  K=1 test declines both distinct openings; unrestricted finite play
  certifies both. Increasing the base to 4x8 K=3 closed the even ladder.
  5x7 and 5x9 empty tests both decline. Do not repeat unchanged: the latter
  already cost 25,040,898 memo entries. See lift.csv for all tested cases.
* Charging the reply to the last drop or treating overlapping guaranteed
  lines as independent is unsound. See COUNTEREXAMPLES and shortcuts.json.
* Timing: the four-rule combination did not beat pairing across the 24
  held-out roots. Dropping D helped relative to all on the fresh 9x5 case,
  not enough to beat pairing. Do not promote a default from one empty board.
* H's crossing guard alone cannot certify the empty 5x7 upper or the
  5x6 center/edge lower bound. See [frontier.md](frontier.md); the
  failed search does not imply an actual winning attack.
* I's parity rays decline 5x7 even after repairing the early vertical
  test. Neither the low-only game nor the finite game with all A attacks
  but no B top wins explains this failure: both controls pass. See
  [frontier.md](frontier.md) before designing another lifting guard.
* K's exact physical minimax at the last virtual turn does not cure
  uncertainty about the earlier history on 5x9. The version omitting
  above-ceiling checks altogether at that turn passes but is unsound
  as a certificate. Do not mistake either result for a solved root.
* L's `11` does not lift, but `12` succeeds. Even `2` declined in
  L8, M8, L10 and M10. The relaxed M8 edge strategy proves the root;
  the even center question is separate. Do not retry those restrictions
  unchanged. See [visible.csv](visible.csv).
