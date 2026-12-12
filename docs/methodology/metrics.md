# Analytical methodology

All calculations are deterministic Python functions in
`backend/save_assistant/analytics/` with unit tests. The runtime AI never computes
these numbers; it reads them through tools. Each response carries the methodology
version (`analytics/methodology.py`); changing a formula bumps its version.

## Missing data
`null` means not available. It is never treated as `0`. Functions return a
`reason` when a value cannot be computed (`statistic missing`, `minutes missing`,
`no minutes played`, `comparison pool too small`, …).

## per90/1
`per90 = count / minutes × 90`. Only for statistics declared `stat_kind: count`.
Rates (`rate`, `rating`) are shown as exported and never re-normalised. Requires
exactly one `stat_kind: minutes` field among the mappings that produced the data.

## minutes-bands/1 (sample reliability)
`low` below `reliability_low_below_minutes`, `high` from
`reliability_high_from_minutes`, `moderate` between, `unknown` without minutes.
Defaults 450 / 1350 minutes are **configurable operating defaults, not validated
constants**; every result reports the thresholds used.

## percentile-midrank/1
`pct = 100 × (count_below + 0.5 × count_equal) / n` within an explicit pool,
missing values excluded. Not reported when the pool has fewer than
`min_percentile_pool` (default 5) values. In performance tables, the pool is the
players listing the chosen position group, in the chosen scope, whose minutes
band is not `low`; low-sample players get values but no percentile. Pools that
mix competitions carry a caveat: there is **no league-strength adjustment**.

## Position groups
From FM position notation (when the mapping opts in): GK; D(C)=CB; D(R/L)=FB;
WB(R/L)=WB; DM; M(C)=CM; M(R/L)=WM; AM(C)=AM; AM(R/L)=W; ST. A player belongs
to every group their listed positions cover; no primary position is inferred.
**The notation parser has not yet been verified against a real FM27 export.**

## No composite scores
There is no overall rating or ranking index. Recruitment compares candidates
metric by metric with the current squad's median and best in the same group;
sorting is only by a metric the user chooses. This avoids double-counting
correlated metrics (e.g. goals, goals per 90, conversion).

## role-profile-weighted-mean/1
Role fit = weighted mean of the attributes **the user** listed for a role, on
the export's attribute scale. Range values (scouting uncertainty) use the
midpoint and are reported as estimated. Missing attributes are excluded and the
weight coverage is reported. It is not a performance prediction.

## snapshot-delta/1 (development)
Difference between the first and latest snapshots that contain attributes. Only
observed values; no projection of future development or hidden potential.

## competition-context/1
Per-90 percentile within the same competition and across all imported players
(eligible: minutes ≥ low threshold). Transferability is assessed only when the
user has entered ordinal levels for both competitions, and then only as a
qualitative note. Imported pools are just the exported players, not full leagues.

## wage-structure/1
Total, distribution, top-3/top-5 share, by player and by position group (a
player listed in several groups has the wage split evenly). Unit as declared in
the mapping; no currency or period conversion.

## confidence-rules/1
Confidence in the **evidence**, not a probability of success. Factors are rated
high/moderate/low/unknown; overall = weakest rated factor, `unknown` caps the
result at moderate, all-unknown gives low. Helper factors: completeness
(share of required fields), minutes band, staleness (≤30 / ≤120 in-game days —
defaults). Reasons are always returned.

## Tactical structural checks (tactical-structural-checks/1)
For a user-entered setup: is each assigned player listed for the slot position,
role-profile fit where defined, empty slots, players in several slots, slot count,
duty distribution, depth (other squad players listed for the slot). What-if
re-runs the same checks on a modified copy. **No match-engine simulation.**
