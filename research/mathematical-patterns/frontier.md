# Series 2: lifting five-column strategies

## H. Test a dangerous frontier, not a blanket reply requirement

Starting point: [G](proofs.md#g-pumping-the-ceiling-of-a-dynamic-policy).
Rows are zero-based, T = H-1. The same one virtual top token per column
simulates an arbitrary odd positive number of real cells above the low
board (rows 0 through T-1). Keep compulsory follow only on an A attack
at T-1, unless B wins below T. Ignore A,B pairs high in the column as
in G. In the low board the new strategy can now make real choices on
three previously restricted rows. The risk is a diagonal straddling T.

An A four entirely at or above T has four B supports if nonvertical,
and a vertical crossing T is impossible. For each diagonal crossing T
test a necessary condition for a first A win: its low members belong
to A, **all** high columns are filled through T-1, and the unique member
at T has B immediately below. Conditional on completion all higher
supports must belong to B too. If the union of these supports and old B
already contains a four, the attack cannot win first. Otherwise keep
the attack as a possible loss, even if the high colors might not realize it.
Check danger before an A turn (including invisible pairs) and when A
adds the last low member, **before** any B reply. On the latter move
the high cells may already be A. Test B low wins before handing back the
turn. This is an overapproximation of attacks, not extra defender choices.

**Negative**: [first trials](frontier.csv) (GCC 13.3 `-O3 -Wall -Wextra
-std=c++20 -DFRONTIER -DBOARD_WIDTH=5 -DBOARD_HEIGHT=7 lift.cpp`, pass
`-`; repeat with H=6 and histories `2`, `0`). The 5x7 empty upper test
declined after 13,443,823 states. Both 5x6 opening lower tests declined.
This concerns only the abstraction. The test assumes every higher
support is B without asking how its column got there.
