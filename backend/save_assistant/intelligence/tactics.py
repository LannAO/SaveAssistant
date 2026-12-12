"""Tactical Intelligence: structural checks on a user-entered tactical setup.

This does not simulate the match engine. It checks whether assigned players
are listed for the slot's position, role-profile fit (if the user defined a
profile for that role), duplicates, empty slots and depth per slot. What-if
re-runs the same checks on a modified copy and reports the differences.
"""

from __future__ import annotations

import copy

from sqlalchemy.orm import Session

from save_assistant.analytics import methodology as M
from save_assistant.analytics.profiles import role_profile_score
from save_assistant.core.i18n import tr
from save_assistant.intelligence import snapshots as S
from save_assistant.memory.schemas import TacticalSetupBody
from save_assistant.persistence.models import RoleProfile
from save_assistant.persistence.repo import scoped


def latest_role_profiles(session: Session, save_id: str) -> dict[str, RoleProfile]:
    out: dict[str, RoleProfile] = {}
    for p in session.scalars(scoped(RoleProfile, save_id).order_by(RoleProfile.version)):
        out[p.role] = p
    return out


def _listed_for(snap, position: str, side: str) -> bool | None:
    pos = snap.data.get("positions") or {}
    parsed = pos.get("parsed")
    if not parsed:
        return None
    return any(p["position"] == position and (p["side"] == side or not side) for p in parsed)


def analyze(session: Session, save_id: str, body: dict) -> dict:
    setup = TacticalSetupBody.model_validate(body)
    squad = S.current_squad(session, save_id)
    names = S.player_names(session, save_id, squad)
    profiles = latest_role_profiles(session, save_id)
    slots, issues = [], []
    assigned: dict[str, list[str]] = {}
    for slot in setup.slots:
        entry = {"slot_id": slot.slot_id, "position": slot.position, "side": slot.side,
                 "role": slot.role, "duty": slot.duty, "player_id": slot.player_id}
        if slot.player_id:
            assigned.setdefault(slot.player_id, []).append(slot.slot_id)
            snap = squad.get(slot.player_id)
            if snap is None:
                entry["player_status"] = "not in current squad"
                issues.append({"slot_id": slot.slot_id, "issue": tr("assigned player is not in the current squad")})
            else:
                entry["player_name"] = names[slot.player_id]
                listed = _listed_for(snap, slot.position, slot.side)
                entry["listed_for_position"] = listed
                if listed is False:
                    issues.append({"slot_id": slot.slot_id,
                                   "issue": tr("{name} is not listed for {position} {side}", name=names[slot.player_id], position=slot.position, side=slot.side or "").strip()})
                if slot.role and slot.role in profiles:
                    entry["role_profile"] = role_profile_score(snap.data, profiles[slot.role].attributes)
                    entry["role_profile"]["profile_version"] = profiles[slot.role].version
                elif slot.role:
                    entry["role_profile"] = {"note": tr("No role profile defined for '{role}'.", role=slot.role)}
        else:
            issues.append({"slot_id": slot.slot_id, "issue": tr("no player assigned")})
        alternatives = [
            {"player_id": pid, "name": names[pid]}
            for pid, s in squad.items()
            if pid != slot.player_id and _listed_for(s, slot.position, slot.side)
        ]
        entry["depth"] = {"alternatives_listed_for_position": len(alternatives), "players": alternatives}
        slots.append(entry)
    for pid, sl in assigned.items():
        if len(sl) > 1:
            issues.append({"slot_id": ",".join(sl), "issue": tr("{name} is assigned to several slots", name=names.get(pid, pid))})
    if len(setup.slots) != 11:
        issues.append({"slot_id": None, "issue": tr("setup has {n} slots, not 11", n=len(setup.slots))})
    duties = {}
    for s in setup.slots:
        if s.duty:
            duties[s.duty] = duties.get(s.duty, 0) + 1
    return {
        "formation": setup.formation,
        "slots": slots,
        "issues": issues,
        "duty_distribution": duties,
        "methodology": M.TACTICAL,
        "limits": tr("Structural checks only; no match-engine simulation."),
    }


def what_if(session: Session, save_id: str, body: dict, changes: list[dict]) -> dict:
    """changes: [{"slot_id": ..., "player_id"?: ..., "role"?: ..., "duty"?: ...}]"""
    base = analyze(session, save_id, body)
    modified = copy.deepcopy(body)
    by_id = {s["slot_id"]: s for s in modified["slots"]}
    applied = []
    for ch in changes:
        slot = by_id.get(ch.get("slot_id"))
        if slot is None:
            applied.append({"change": ch, "applied": False, "reason": tr("unknown slot")})
            continue
        for k in ("player_id", "role", "duty", "position", "side"):
            if k in ch:
                slot[k] = ch[k]
        applied.append({"change": ch, "applied": True})
    after = analyze(session, save_id, modified)
    before_issues = {(i["slot_id"], i["issue"]) for i in base["issues"]}
    after_issues = {(i["slot_id"], i["issue"]) for i in after["issues"]}
    return {
        "label": "hypothesis — structural comparison, not a prediction of match outcomes",
        "changes": applied,
        "issues_resolved": [{"slot_id": s, "issue": i} for s, i in before_issues - after_issues],
        "issues_introduced": [{"slot_id": s, "issue": i} for s, i in after_issues - before_issues],
        "before": base,
        "after": after,
    }
