# Elkins Scout Live — v3

Cloud bridge for the Elkins Dynasty project. Uses Sleeper's public read-only API.
The Boys starts from league `1353413006104485888`; Scout follows only a verified
successor whose previous_league_id points to the current league and which contains
the Scout manager. Prior-season data is archived by league ID when rollover occurs.

## Reading Scout

Start with [snapshot/manifest.json](snapshot/manifest.json). It records the last
successful check, league ID, season, data generation timestamp, file sizes, SHA-256
hashes and record counts. A stale manifest means a fresh check has not been published.

| File | Contents |
| --- | --- |
| league.json | Rules, scoring, NFL state and user |
| rosters.json | Every roster, players, settings and standings |
| transactions.json | Completed, pending and failed transactions with picks |
| draft_picks.json | Future/traded picks and drafts |
| matchups.json | Available weekly matchups, player scores and winner/loser brackets |
| free_agents.json | Unrostered QB/RB/WR/TE pool |
| scout_snapshot.json | Backward-compatible schema-2 combined snapshot |

Section files use compact JSON. If a section exceeds 850 KB, its index lists
numbered parts and the chunked key. Read those parts in order to reconstruct the
section. The legacy monolith may still exceed GitHub Contents API inline limits;
use the Git blob endpoint or raw URL to read it. Read all files at the same commit
to avoid cross-refresh inconsistency.

## Refresh

GitHub Actions requests a refresh four times an hour, at minutes 7, 22, 37 and 52,
and on relevant code pushes or manual dispatch. GitHub does not guarantee schedule
timing. The workflow runs unit tests before fetching Sleeper data. A request
failure stops publication instead of silently dropping transactions. The manifest
is republished after each successful check, even if the legacy snapshot is unchanged.

Run locally with Python 3.12: `python -m unittest -v`, then `python scout_sync.py`.
No credentials or always-on personal computer are required.
