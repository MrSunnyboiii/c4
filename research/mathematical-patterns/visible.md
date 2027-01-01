# Series 3: making the first pair visible

## L. Promote the first pair to the colored board (in progress)

[K](frontier.md#k-pinned-supports-on-adjacent-extensions) lost the
distinction between B actually occupying row 6 and B consuming a token
after an invisible AB pair. Store rows 6 and 7 literally instead. With
at least nine cells per column, A entering an untouched high region
cannot be at ceiling. B may answer above (or win immediately), and A
can spend the virtual token only at row 8. B entering an untouched
region now always owns row 6, even on a delayed reply. The state and
any witness must distinguish all these cases. A negative synthesis
will not imply a forced loss.

Try empty 5x9 with mandatory follow at 6,7, then relax row 6 if needed.
The older G failure on 5x9 mandated replies starting at **4**; do not
repeat it. Use the H crossing test at 8 and exact keys, with one
independent synthesis unit per opening up to reflection. Keep the
production solver, previous benchmarks and certificates unchanged.
