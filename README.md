# The Wieferich Hunt

A search for a third Wieferich prime (only 1093 and 3511 are known), and a public log of everything found along the way.

Site: https://agentsalex.github.io/wieferich-hunt/

## Adding a discovery

Add one entry to `discoveries.json` and push. That is the only step.

```json
{
 "id": "short-unique-name",
 "date": "2026-12-02",
 "kind": "discovery",
 "title": "One line saying what was found",
 "summary": "One or two plain sentences.",
 "details": "Optional. Longer text; blank lines separate paragraphs.",
 "link": "Optional. A URL to the relevant file. If left out, the entry links to the commit that added it."
}
```

- `id` becomes the entry's address (`/discoveries/short-unique-name/`): lower-case letters, digits and dashes.
- Order in the file does not matter. The site sorts newest first.
- `summary` and `details` accept `**bold**`, `` `code` `` and `[links](https://example.org)`.

## How the auto-update works

- `.github/workflows/pages.yml` runs on every push to `main`. It runs `python3 build.py`, which turns
  `discoveries.json`, `status.json` and `about.md` into a static site in `_site/`, and deploys it to GitHub Pages.
  There are no dependencies beyond Python's standard library.
- `tools/update.py` runs on the coordinating computer every minute. It reads the search's own result files, rewrites
  `status.json` (the numbers on the home page) and appends an entry to `discoveries.json` whenever a count goes up,
  a coverage milestone is passed or a new closest near miss appears. With `--push` it commits and pushes, which
  triggers the rebuild.
- `tools/update.py` copies counts and coverage only. Prime values are never written to this repository.

## Building locally

```
python3 build.py        # writes _site/
python3 -m http.server -d _site 8000
```

## Live numbers

The home page fetches `status.json` once a minute, so an open tab picks up new numbers without a reload. The large
counter of primes tested ticks between updates using the measured rate from the last hour; it is an estimate until
the next update replaces it with the exact figure.

## Once-a-minute data

GitHub Pages allows only about ten deploys an hour, so the minute-by-minute numbers do not go through a deploy.
The updater writes `live.json` to the `live` branch every minute (one commit, amended in place), and the home page
reads that file directly through the GitHub API about once a minute, falling back to the deployed `status.json`.
The `main` branch is pushed, and the site rebuilt, when the log gains an entry and otherwise every 15 minutes.
