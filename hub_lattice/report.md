# Hub-lattice on the 15 longest puzzles

The checkout's best complete portfolio is `/Volumes/pics/kaggle/santa/submission_124472.csv` (124,472 instructions). There is no `best_programs.csv` or 124,448 file in this checkout. Fourteen stated lengths match that file. `scored_0744` is 261 in the file and 260 in the stated 124,448 portfolio, so a replacement had to be strictly shorter than the smaller of the two.

Hidden-base integers came from the same continued-fraction and gcd test described in the public notes (residual at most 2^16, multiplier at most 64). The santa-2026-tools repo is not on this Mac. Its triwalk runner was not run. fpylll is not installed; relations used an exact small-coefficient search plus a pure-numpy LLL check.

| puzzle | old (file) | stated bar | new | delta | referee | kept |
|---|---:|---:|---:|---:|---|---|
| `scored_0183` | 265 | 265 | 715 | 450 | pass | no |
| `scored_0069` | 262 | 262 | 728 | 466 | pass | no |
| `scored_0218` | 262 | 262 | 720 | 458 | pass | no |
| `scored_0051` | 260 | 260 | 724 | 464 | pass | no |
| `scored_0744` | 261 | 260 | 724 | 463 | pass | no |
| `scored_0321` | 259 | 259 | 729 | 470 | pass | no |
| `scored_0729` | 259 | 259 | 720 | 461 | pass | no |
| `scored_0269` | 257 | 257 | 722 | 465 | pass | no |
| `scored_0450` | 257 | 257 | 736 | 479 | pass | no |
| `scored_0774` | 257 | 257 | 715 | 458 | pass | no |
| `scored_0255` | 256 | 256 | 734 | 478 | pass | no |
| `scored_0258` | 256 | 256 | 699 | 443 | pass | no |
| `scored_0405` | 256 | 256 | 689 | 433 | pass | no |
| `scored_0129` | 254 | 254 | 729 | 475 | pass | no |
| `scored_0168` | 254 | 254 | 695 | 441 | pass | no |

Steps saved against the bars: **0**. No puzzle improved. Every refereed candidate is longer than its portfolio row.

## Why each puzzle won or missed

`scored_0183` — No exact short relation survived the value limit. The closest small-coefficient combination leaves a 39-bit residual ((-1*t12-1*t14)-(-3*t0-1*t26)), so it is not an identity and a correction of that size cannot repay itself under a 265-step row. The best convergent hub is 38 bits away from an exact ratio (the public hidden-base window is 16 bits; support inside that window was 1). Paying once for a factored multiply basis still costs about 1035 ops, and the smooth-difference spanning basis about 1138 ops. The shortest schedule that passed the referee is a base-44 Horner trie of 715 instructions (peak 48 registers), 450 above the portfolio row, so it misses a strict win by 451 steps.

`scored_0069` — No exact short relation survived the value limit. The closest small-coefficient combination leaves a 35-bit residual ((-2*t2-3*t31)-(-1*t9-3*t28)), so it is not an identity and a correction of that size cannot repay itself under a 262-step row. The best convergent hub is 43 bits away from an exact ratio (the public hidden-base window is 16 bits; support inside that window was 1). Paying once for a factored multiply basis still costs about 951 ops, and the smooth-difference spanning basis about 1153 ops. The shortest schedule that passed the referee is a base-36 Horner trie of 728 instructions (peak 48 registers), 466 above the portfolio row, so it misses a strict win by 467 steps.

`scored_0218` — No exact short relation survived the value limit. The closest small-coefficient combination leaves a 34-bit residual ((-2*t16-1*t22)-(-2*t5-3*t13)), so it is not an identity and a correction of that size cannot repay itself under a 262-step row. The best convergent hub is 45 bits away from an exact ratio (the public hidden-base window is 16 bits; support inside that window was 1). Paying once for a factored multiply basis still costs about 1000 ops, and the smooth-difference spanning basis about 1165 ops. The shortest schedule that passed the referee is a base-44 Horner trie of 720 instructions (peak 48 registers), 458 above the portfolio row, so it misses a strict win by 459 steps.

`scored_0051` — No exact short relation survived the value limit. The closest small-coefficient combination leaves a 35-bit residual ((-1*t0-4*t26)-(-4*t9-2*t30)), so it is not an identity and a correction of that size cannot repay itself under a 260-step row. The best convergent hub is 42 bits away from an exact ratio (the public hidden-base window is 16 bits; support inside that window was 1). Paying once for a factored multiply basis still costs about 1019 ops, and the smooth-difference spanning basis about 1136 ops. The shortest schedule that passed the referee is a base-44 Horner trie of 724 instructions (peak 48 registers), 464 above the portfolio row, so it misses a strict win by 465 steps.

`scored_0744` — No exact short relation survived the value limit. The closest small-coefficient combination leaves a 36-bit residual ((-3*t8-2*t27)-(-3*t14-2*t22)), so it is not an identity and a correction of that size cannot repay itself under a 261-step row. The best convergent hub is 44 bits away from an exact ratio (the public hidden-base window is 16 bits; support inside that window was 1). Paying once for a factored multiply basis still costs about 975 ops, and the smooth-difference spanning basis about 1175 ops. The shortest schedule that passed the referee is a base-44 Horner trie of 724 instructions (peak 48 registers), 463 above the portfolio row, so it misses a strict win by 464 steps.

`scored_0321` — No exact short relation survived the value limit. The closest small-coefficient combination leaves a 36-bit residual ((-1*t2-4*t19)-(-2*t12-3*t19)), so it is not an identity and a correction of that size cannot repay itself under a 259-step row. The best convergent hub is 43 bits away from an exact ratio (the public hidden-base window is 16 bits; support inside that window was 1). Paying once for a factored multiply basis still costs about 977 ops, and the smooth-difference spanning basis about 1117 ops. The shortest schedule that passed the referee is a base-32 Horner trie of 729 instructions (peak 48 registers), 470 above the portfolio row, so it misses a strict win by 471 steps.

`scored_0729` — No exact short relation survived the value limit. The closest small-coefficient combination leaves a 38-bit residual ((-4*t6-3*t9)-(-3*t12-1*t22)), so it is not an identity and a correction of that size cannot repay itself under a 259-step row. The best convergent hub is 43 bits away from an exact ratio (the public hidden-base window is 16 bits; support inside that window was 1). Paying once for a factored multiply basis still costs about 1015 ops, and the smooth-difference spanning basis about 1146 ops. The shortest schedule that passed the referee is a base-44 Horner trie of 720 instructions (peak 48 registers), 461 above the portfolio row, so it misses a strict win by 462 steps.

`scored_0269` — No exact short relation survived the value limit. The closest small-coefficient combination leaves a 37-bit residual ((-4*t10-1*t15)-(-3*t3-2*t20)), so it is not an identity and a correction of that size cannot repay itself under a 257-step row. The best convergent hub is 44 bits away from an exact ratio (the public hidden-base window is 16 bits; support inside that window was 1). Paying once for a factored multiply basis still costs about 978 ops, and the smooth-difference spanning basis about 1155 ops. The shortest schedule that passed the referee is a base-32 Horner trie of 722 instructions (peak 48 registers), 465 above the portfolio row, so it misses a strict win by 466 steps.

`scored_0450` — No exact short relation survived the value limit. The closest small-coefficient combination leaves a 36-bit residual ((-2*t6-3*t13)-(1*t19-4*t20)), so it is not an identity and a correction of that size cannot repay itself under a 257-step row. The best convergent hub is 45 bits away from an exact ratio (the public hidden-base window is 16 bits; support inside that window was 1). Paying once for a factored multiply basis still costs about 985 ops, and the smooth-difference spanning basis about 1176 ops. The shortest schedule that passed the referee is a base-42 Horner trie of 736 instructions (peak 48 registers), 479 above the portfolio row, so it misses a strict win by 480 steps.

`scored_0774` — No exact short relation survived the value limit. The closest small-coefficient combination leaves a 34-bit residual ((-3*t8-1*t29)-(-4*t5-2*t12)), so it is not an identity and a correction of that size cannot repay itself under a 257-step row. The best convergent hub is 45 bits away from an exact ratio (the public hidden-base window is 16 bits; support inside that window was 1). Paying once for a factored multiply basis still costs about 1010 ops, and the smooth-difference spanning basis about 1136 ops. The shortest schedule that passed the referee is a base-42 Horner trie of 715 instructions (peak 48 registers), 458 above the portfolio row, so it misses a strict win by 459 steps.

`scored_0255` — No exact short relation survived the value limit. The closest small-coefficient combination leaves a 34-bit residual ((2*t1-3*t12)-(-1*t8-1*t27)), so it is not an identity and a correction of that size cannot repay itself under a 256-step row. The best convergent hub is 45 bits away from an exact ratio (the public hidden-base window is 16 bits; support inside that window was 1). Paying once for a factored multiply basis still costs about 992 ops, and the smooth-difference spanning basis about 1169 ops. The shortest schedule that passed the referee is a base-32 Horner trie of 734 instructions (peak 48 registers), 478 above the portfolio row, so it misses a strict win by 479 steps.

`scored_0258` — No exact short relation survived the value limit. The closest small-coefficient combination leaves a 37-bit residual ((-4*t6-1*t28)-(-4*t7-1*t25)), so it is not an identity and a correction of that size cannot repay itself under a 256-step row. The best convergent hub is 45 bits away from an exact ratio (the public hidden-base window is 16 bits; support inside that window was 1). Paying once for a factored multiply basis still costs about 973 ops, and the smooth-difference spanning basis about 1097 ops. The shortest schedule that passed the referee is a base-44 Horner trie of 699 instructions (peak 48 registers), 443 above the portfolio row, so it misses a strict win by 444 steps.

`scored_0405` — No exact short relation survived the value limit. The closest small-coefficient combination leaves a 36-bit residual ((-2*t16-1*t28)-(-1*t4-3*t20)), so it is not an identity and a correction of that size cannot repay itself under a 256-step row. The best convergent hub is 45 bits away from an exact ratio (the public hidden-base window is 16 bits; support inside that window was 1). Paying once for a factored multiply basis still costs about 945 ops, and the smooth-difference spanning basis about 1108 ops. The shortest schedule that passed the referee is a base-44 Horner trie of 689 instructions (peak 48 registers), 433 above the portfolio row, so it misses a strict win by 434 steps.

`scored_0129` — No exact short relation survived the value limit. The closest small-coefficient combination leaves a 34-bit residual ((-3*t9-4*t20)-(-2*t6-3*t28)), so it is not an identity and a correction of that size cannot repay itself under a 254-step row. The best convergent hub is 45 bits away from an exact ratio (the public hidden-base window is 16 bits; support inside that window was 1). Paying once for a factored multiply basis still costs about 967 ops, and the smooth-difference spanning basis about 1152 ops. The shortest schedule that passed the referee is a base-32 Horner trie of the three start-quotients, multiplied back by those starts, at 729 instructions (peak 48 registers), 475 above the portfolio row, so it misses a strict win by 476 steps. The plain base-42 trie was 732.

`scored_0168` — No exact short relation survived the value limit. The closest small-coefficient combination leaves a 34-bit residual ((-1*t19-2*t29)-(-1*t2-3*t22)), so it is not an identity and a correction of that size cannot repay itself under a 254-step row. The best convergent hub is 45 bits away from an exact ratio (the public hidden-base window is 16 bits; support inside that window was 1). Paying once for a factored multiply basis still costs about 960 ops, and the smooth-difference spanning basis about 1126 ops. The shortest schedule that passed the referee is a base-32 Horner trie of one start-quotient, multiplied back by that start, at 695 instructions (peak 48 registers), 441 above the portfolio row, so it misses a strict win by 442 steps. The plain base-32 trie was 699.

The Horner trie is the set-cover that paid once for a one-element multiply basis and the hot digits, then derived every target in a shared prefix chain. The factor DAG and the difference spanning tree pay once for a prime basis and still need a private cofactor or a private difference for almost every target, because pairwise gcds of the targets stay small and no 1–3 operation identity connects two targets inside the value limit.

## Review 4:30 Asia/Jerusalem

Signed digits and wider bases did not beat the table above. On `scored_0183`, balanced digits in base 32, 44, 48, 64, 96 and 128 change the prefix count by at most a few nodes (368 unsigned versus 371 signed at base 32). Refereed Horner lengths for bases 48 through 256 bottom out at 718 for base 64, against 715 for base 44. Bases past 128 mostly fail the 48-register schedule or land above 900 because the digit table no longer fits.

Inside the 715-value base-44 program there are 666 distinct integers and only 7 subtraction identities among values of 20 bits or more. Low 16 bits and high 16 bits of the 32 targets are all distinct. One pair of 200-smooth cofactors has a 9-bit rough difference; the next pairs are 26 bits and up, so that pair is not a spanning chain.

Score saved this round: 0. No submission. Next lever is a product recipe beam that introduces new hubs, not another radix table.

## Review 5:00 Asia/Jerusalem

The product beam and the shared-cofactor chain do not beat the Horner tries, and they do not reach the portfolio bars.

On `scored_0183` a six-round beam (width 28, seeded with 1..32 and the start) grew a pool of 161 values and hit 0 targets. The best divisor it found never moved the median remaining cofactor below 56 bits, so multiplication among small hubs does not reach the large prime cofactors.

Stripping primes at most 10,000 leaves 32 rough cofactors whose own Horner trie is 588 instructions (base 44), 127 shorter than the 715-instruction trie of the full targets. Putting the targets back costs more than those 127 steps: the smooth parts are 27 distinct integers, median 11 bits, and a shared chain plus 32 recombining multiplies is about 150 operations. The same gap appears at bounds 100 and 1,000 (cofactor tries of 665 and 625). The pieces are individually shorter; the product that rebuilds each target is not.

Score saved this round: 0. No submission. Next lever: use the one unusually smooth cofactor-difference (9-bit rough part) as a bridge between two large primes, and measure whether that bridge shortens a refereed program by more than a few dozen steps. A few dozen would still leave the tries about 400 above the bars.

## Review 5:30 Asia/Jerusalem

The cofactor-difference bridge does not shorten the refereed Horner programs. It costs more than the private tail it would replace, so it was not inserted into a full program and no row was replaced.

On `scored_0183` the base-44 trie is still 715 instructions. Private tails are 9/10/11 nodes (329 nodes across 32 targets), about 18–22 operations once the shared prefix and digit table are paid for. The smoothest difference of two cofactors (primes above 200 removed) is `31822647792732` = 2^2 · 3^9 · 17 · 29 · 31 · 53 · 499, between the cofactors of targets 24 and 30 (45 bits and 39 bits). A scheduled build of that difference from the starts is 68 instructions and peaks at 24 registers. With digits through 43 already live, only 53 and 499 are new, and the marginal cost is still about 30–35 operations plus the add that recovers the second cofactor. That is more than one private tail. The next cofactor differences have 11-bit largest prime factors. On `scored_0405` the trie is 689, tails are 10/10/11, and the best cofactor difference (largest prime factor 2083, 12 bits) builds in about 45 operations.

Raw target differences are worse. Across all 15 puzzles the smoothest target−target value is itself prime, 54–57 bits (omega 1). No pair has omega at most 6 and a largest prime factor at most 100, so there is no spanning set of cheap bridges.

Score saved this round: 0. Submissions used: 0 of 50. A Kaggle submission needs a full 1,000-row portfolio strictly shorter than 124,472; these candidates are longer, so none was sent. `improved.csv` and `submission_slice.csv` stay header-only. Closest miss is still `scored_0405`, 689 versus a bar of 256, 434 steps short of a strict win.

Next lever: common unaligned bit-windows. The trie already shares aligned prefixes. A window that repeats at different shifts is the remaining common subexpression. Prior limb counts say the hottest 8-bit window appears only about five times, so the expected saving is tens of steps, not the ~450 still open.

## Review 6:00 Asia/Jerusalem

Unaligned bit-windows do not produce a shared hub, and the few start-divisors that do shorten a trie miss the portfolio bars by about 440 steps.

No right-shift of 16 bits or more is shared by two targets on any of the 15 puzzles. Base-44 prefixes of 12 bits or more have at most one pair per puzzle that differs by a single digit (1–43), so grafting one prefix onto another with an add saves a few operations, not a chain. Overlapping 8-bit windows do repeat: on `scored_0183` the byte 255 occurs 18 times in 1,673 windows, and the hottest byte on the other puzzles is 12–16. Those repeats sit at arbitrary bit offsets. Using one requires doubling the accumulator to that offset, which is the cost the base-44 multiply already replaces, so the repeats are not a shorter schedule. Aligned bytes, the ones a Horner digit can use, top out at 4–6 copies.

Where a start divides a target, the quotient was built in the trie and multiplied back by the start while that register was live. The referee accepted these programs. Two of them beat the previous trie and still miss the bar:

| puzzle | previous trie | divisor graft | bar | referee |
|---|---:|---:|---:|---|
| `scored_0129` | 732 | 729 (base 32, three quotients) | 254 | pass |
| `scored_0168` | 699 | 695 (base 32, one quotient) | 254 | pass |
| `scored_0069` | 728 | 734 | 262 | pass, longer |

Eight quotients on `scored_0069` lose more prefix sharing than the shorter integers save. `scored_0183` and `scored_0405` have no such divisor; they stay 715 and 689.

Score saved this round: 0. Submissions used: 0 of 50. `improved.csv` and `submission_slice.csv` stay header-only. Closest miss is still `scored_0405`, 689 versus 256, 434 steps short of a strict win.

Next lever: mixed-radix Horner, a different base at each depth, chosen to cut new prefixes. The single-base tries are already the shortest refereed programs; a per-level base can only help if high digits collide more than they do in base 44.
