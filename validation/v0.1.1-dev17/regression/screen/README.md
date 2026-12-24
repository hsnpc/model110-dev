# A8 intermediate regression evidence

In this directory dev17 refers to A8, SHA-256 d448c42d685276e68531caf8b8937559813c09201db2984362522422eefadf6f. See the parent report for A9, the selected candidate. The A8 coverage file distinguishes direct and retained rows.

A8 reran 366 natural starts, 864 unison streams, 2,967 auxiliary trials, 14 off-grid streams, 81 continuous streams, 84 reversals, 84 holds and four zero-pad private recording traces. All 15 decoded file hashes matched their frozen inputs. The other 89 recording traces are retained. The separate 19 optional host fixture checks were skipped.

Here the dev16 comparison changes 24 callbacks on 16 starts and 43 callbacks on four holds. There is no change to any paired response time. The four nearest-interval direction losses on plk_han_072_042 also occur on A9. The parent README describes the retained-output assumption and the scope of the tests.
