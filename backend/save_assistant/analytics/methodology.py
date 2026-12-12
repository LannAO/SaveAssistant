"""Methodology versions. Any change to a formula bumps its version; stored
results keep the version that produced them (brief §9.9)."""

PER90 = "per90/1"
PERCENTILE = "percentile-midrank/1"
RELIABILITY = "minutes-bands/1"
CONFIDENCE = "confidence-rules/1"
ROLE_PROFILE = "role-profile-weighted-mean/1"
DEVELOPMENT = "snapshot-delta/1"
SQUAD = "squad-overview/1"
TACTICAL = "tactical-structural-checks/1"
FINANCE = "wage-structure/1"
COMPETITION = "competition-context/1"

ALL = {
    "per90": PER90,
    "percentile": PERCENTILE,
    "reliability": RELIABILITY,
    "confidence": CONFIDENCE,
    "role_profile": ROLE_PROFILE,
    "development": DEVELOPMENT,
    "squad": SQUAD,
    "tactical": TACTICAL,
    "finance": FINANCE,
    "competition": COMPETITION,
}
