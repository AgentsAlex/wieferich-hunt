# How it works

## The question

A Wieferich prime is a prime p for which p² divides 2ᵖ⁻¹ − 1. By Fermat's little theorem p itself always divides 2ᵖ⁻¹ − 1; a Wieferich prime is one where p divides it a second time. Only two are known: 1093 (found by Meissner in 1913) and 3511 (found by Beeger in 1922). Nobody knows whether there is a third, or whether there are infinitely many. Earlier searches checked every prime up to about 2^64 without finding one.

## The Fermat quotient and near misses

For a prime p, the Fermat quotient to base 2 is q = (2ᵖ⁻¹ − 1)/p, reduced modulo p and written as a number between -p/2 and p/2. A Wieferich prime is exactly a prime whose quotient is 0.

For a prime that is not special, the quotient behaves like a random number of the same size as p. A **near miss** is a prime whose quotient is unusually small for its size. The site measures this by the closeness |q|/p: a hit would score exactly 0. For primes near 2^64 a typical quotient has 19 digits, so a quotient of six or seven digits is a very close call.

Near misses are expected by chance, at a predictable rate. They are not evidence that a hit is near, but they are a useful check that the search is working and covering what it claims.

## The searches

Each search below has its own section and its own numbers on the site.

1. **Wieferich primes, base 2.** Every prime from 2^64 upward, in order, with no gaps. This is the frontier and it is running.
2. **Generalised Wieferich primes.** The same question with 2 replaced by another base a: primes p with aᵖ⁻¹ ≡ 1 (mod p²). The search covers the 7,522 bases from 1053 to 10125 whose prime factors are all at most 2003, for primes above 4.8 × 10^12. Fermat quotients behave like logarithms, q(ab) ≡ q(a) + q(b) (mod p), so the quotients for all these bases follow from those of the primes up to 2003, which makes testing them together cheap. It is paused while it is being made faster.
3. **k-Wall-Sun-Sun primes, open cases.** For each k ≤ 1024 for which no k-Wall-Sun-Sun prime was known (55 values), every prime up to 10^12 has been tested: 21 of these k now have one, and for 19 of them it is certified to be the smallest. The remaining 34 will be continued above 10^12.
4. **k-Wall-Sun-Sun primes, known cases.** For k = 2, 34 and 42, further examples beyond 10^12.
5. **k-Wall-Sun-Sun primes, larger k.** First examples for the 193 open values of k from 1025 to 4096, from 2^22 to about 10^10.
6. **The Q = +1 family.** First Wieferich-type primes of the Lucas sequences U(P, 1), for the 91 open values of P ≤ 1024, from 10^8 to about 2.5 × 10^10.
7. **k-Wall-Sun-Sun primes, k = 3, 5, 6, 10.** All examples up to 10^12. About 65% of this range was done earlier, with nothing new found.
8. **The sequence U(4, 1).** Two Wieferich-type primes are known; this search looks for a third, from 2.5 × 10^10 to 10^15.

All eight searches can run on Argus (below), which delivered its first checked results on 2 December 2026.

### Wall-Sun-Sun and k-Wall-Sun-Sun primes

The Fibonacci numbers start 0, 1 and continue by adding the last two. For a prime p other than 2 and 5, p always divides the Fibonacci number with index p - 1 or p + 1 (which one depends on p modulo 5). A **Wall-Sun-Sun prime** is one where p² divides it. None is known.

Replacing "add the last two" by "add k times the last one to the one before" gives a sequence for each k, and the same question defines **k-Wall-Sun-Sun primes**; k = 1 is the Fibonacci case. For many k an example is known; for others none has been found, and those are the open cases searched here.

### Lucas sequences and the Q = +1 family

All of these sequences are Lucas sequences U(P, Q): start with 0, 1, and form each new term as P times the last one minus Q times the one before. The k-Wall-Sun-Sun sequences are U(k, -1). For a prime p not dividing 2Q(P² - 4Q), p divides the term with index p - 1 or p + 1, and a prime where p² divides it is the analogue of a Wieferich prime. The family with Q = +1, U(P, 1), is the other natural one-parameter family; for many P no example is known yet.

For every one of these sequences the test produces a quotient just as in the base-2 case, so near misses are defined and reported the same way.

## Argus

**Argus** is the single program that runs every search, the base-2 frontier included. Each prime is tested by whichever tests are switched on for it, so one pass over a range can serve several searches, and the same checks are applied to every result. Argus only flags candidates: every flagged result is re-verified with independent exact arithmetic before it counts. It is named after Argus Panoptes, the hundred-eyed watchman of Greek myth. It is being prepared and is not yet running.

## How results are checked

- The scanners run a self-test against stored reference results, including 1093 and 3511, before doing any work, and refuse to run if it fails.
- Each batch of work ends with a summary line giving the range, the number of primes tested and a checksum, so that gaps, overlaps and corrupted results can be detected.
- Every hit and every reported near miss is recomputed with independent software and exact arithmetic before it is counted.
- A claim that a prime is the smallest of its kind is made only after a second, independently written program has re-scanned the whole range below it.
- Random batches are recomputed in full, and a batch that disagrees is discarded and done again.

## Why the values of new primes are withheld

New primes found here have not yet been reported to the people who maintain the relevant tables. Until they are, the site shows how many were found, when, and roughly how large they are, but not the primes themselves, their bases or their values of k. Near misses are shown with their Fermat quotient and size, which is enough to judge them.

## How this site updates

The site is generated from a few small files in its repository: `discoveries.json` (the log), `status.json` (the current numbers) and `live.json` (the live figures). About once a minute the search's result files are summarised into `status.json` and `live.json`, and an open page fetches `live.json` again about once a minute, so the counters move without reloading. Every change to the repository rebuilds and republishes the site automatically.
