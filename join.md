# Join the hunt

**Contributing is not open yet.** At the moment a few people coordinate the work privately. This page explains how taking part is designed to work, so that you know what to expect when it opens. When it does, this page will be updated with the address of the worker program, its published checksum, a contact route and the date from which new contributors are welcome. Until then there is nothing to install.

## What is being searched

A Wieferich prime is a prime p for which 2ᵖ⁻¹ leaves remainder 1 when divided by p². Only two are known, 1093 and 3511, both found long ago. Every prime below about 2^64 has been checked by earlier searches. This project continues beyond that point.

It also looks at close relatives:

- **Generalised Wieferich primes** to other bases, where 2 is replaced by another number a.
- **Wall-Sun-Sun-type primes** for Fibonacci-like sequences, where the same kind of divisibility shows up in a recurrence instead of a power.

## Why a hit is rare

Each prime p produces a remainder (the Fermat quotient) that behaves like a random number between 0 and p-1. A Wieferich prime is one where it happens to be exactly 0, so the chance for a single prime is about 1 in p. Beyond 2^64 that is about one in eighteen billion billion per prime. Heuristics suggest more exist, but they grow very sparse; most of what a search like this produces is a careful record of where nothing was found.

## How taking part will work

1. Your computer downloads a small open-source scanner as source code and compiles it locally.
2. Before any real work, the scanner runs a built-in self-test. Its output must match stored reference results exactly. If it does not, the scanner refuses to run.
3. It then receives a range of primes to test (a batch) and works through it.
4. When the batch is done, it returns a short result file: the count of primes tested, a checksum, and any near misses or hits.
5. The coordinator re-derives every reported near miss and hit with independent exact arithmetic, and recomputes random samples of batches in full. Only then is the work counted.
6. Results appear on this site within minutes.

The scanner pins the exact version of the code it runs by checksum. It uses no network access of its own beyond fetching and returning work, and it never needs administrator rights. You can stop it at any time and start it again later. Stopping abandons the batch in progress; nothing from it is counted, and the coordinator hands that batch out again once its deadline has passed.

## What you will need

An ordinary modern computer running Linux, macOS or Windows (through its Linux subsystem), with a C compiler, Python 3 and git. Faster computers are given larger batches, so any reasonably recent computer can contribute usefully.

## What you will see

Your batches arriving on the site as they are checked, and the near misses your computer finds: primes whose Fermat quotient is unusually small for their size. Near misses are the visible sign that the search is working, and the closest ones are listed on the front page.

## Credit

A possible find is verified independently, by separate software and separate arithmetic, before anything is announced. Finders will be credited by the name they choose. The exact details will be settled and published here before joining opens.

## Practical notes

- **Heat and electricity.** The scanner runs your computer hard for as long as you let it. Expect fans and higher power use.
- **Portable computers** should be plugged in, on a hard surface with good airflow.
- **You choose how much of your computer** to give it (how many parallel threads), and can leave the rest free for your own work.
- **It is safe to stop** at any moment. Closing it abandons the batch in progress, which is handed out again later, after its deadline has passed.

## FAQ

### Is it safe?

The scanner is open source and compiled on your own computer from code you can read. It does not need administrator rights, writes files only inside its own working directory, and talks to the network only to fetch and return work. The code it runs is pinned by checksum.

### What does it cost me?

Electricity, and the use of your computer while it runs. There is no fee and nothing to buy.

### What are the odds?

Low, honestly. Roughly 1 in p for each prime tested, with p beyond 2^64. Nobody knows where the next Wieferich prime is, or whether the search will reach it. Every batch still extends what is known for certain.

### What if my computer makes a mistake?

The self-test catches a broken build before it starts. Every near miss and hit is re-derived independently, and random batches are recomputed in full. A faulty result is discarded and the range is handed out again, so a mistake cannot be counted as checked work.

### Can I check the code?

Yes. The scanner will be published as source code, together with its checksum, when joining opens. You are encouraged to read it before running it.

### When will it open?

Not yet; no date is fixed. The opening, with the worker address, checksum and contact route, will be announced on this page and in the [site feed](https://agentsalex.github.io/wieferich-hunt/feed.xml).

A plain-text version of this page, suitable for handing to an AI coding assistant, is at [join.txt](https://agentsalex.github.io/wieferich-hunt/join.txt).
