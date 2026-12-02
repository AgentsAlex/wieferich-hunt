# How it works

## The question

A Wieferich prime is a prime number p for which p squared divides 2^(p-1) - 1. Only two are known: 1093 (found in 1913) and 3511 (found in 1922). Nobody knows whether there is a third. Earlier searches have checked every prime up to about 2^64 without finding one.

## What this project does

It searches beyond that point, one prime at a time, with scanners written for speed. Every prime from 2^64 upward is tested, in order, and each block of work ends with a checksum line so that gaps and errors can be detected.

Alongside the main search, the same machinery looks for close relatives of Wieferich primes: Wall-Sun-Sun primes (the same question for Fibonacci numbers, where no example is known at all), their generalisations to other sequences, and Wieferich primes to bases other than 2. These turn up more often, and several new ones have been found.

## How results are checked

Every hit is re-verified with independent software before it is counted. Claims that a prime is the smallest of its kind are only made after a second, independently written program has re-scanned the whole range below it. Work returned by other computers is checked on arrival and sampled again by the coordinating machine.

## Why the numbers are not shown

New primes found here have not yet been reported to the people who maintain the relevant tables. Until they are, this site lists what kind of result was found and when, but not the numbers themselves.

## Near misses

For a prime p, the test produces a remainder between 0 and p. A Wieferich prime gives exactly 0. A near miss is a prime whose remainder is tiny compared with p. Near misses are expected by chance and are not evidence that a hit is close, but they are a useful check that the search is working.

## How this site updates

Everything on the site is generated from two small files in the repository: `discoveries.json` (the log) and `status.json` (the current numbers). Every push rebuilds and publishes the site automatically.

## The Fermat quotient

For a prime p, the number 2^(p-1) - 1 is always divisible by p. Divide it by p and take the remainder modulo p, written as a number between -p/2 and p/2: that is the Fermat quotient. A Wieferich prime is exactly a prime whose quotient is 0. The log gives the quotient for every near miss. For primes near 2^64 a typical quotient has 19 digits, so one with six or seven digits is a very close call.
