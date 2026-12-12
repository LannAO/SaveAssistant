import pytest
from sqlalchemy import select

from save_assistant.core.errors import NotFound
from save_assistant.ingestion import service
from save_assistant.intelligence import players, squad
from save_assistant.memory import decisions, documents
from save_assistant.persistence.models import Player
from tests.tokens import UID_MAPPING, import_table, row, table


def test_same_file_same_uids_are_separate_per_save(session, save, other_save, cfg):
    service.create_mapping(session, UID_MAPPING)
    content = table([row(1), row(2)])
    import_table(session, save.id, content)
    b2, dup = import_table(session, other_save.id, content)
    assert not dup and b2.report["new_players"] == 2  # no cross-save matching
    assert len(session.scalars(select(Player)).all()) == 4
    assert squad.squad_overview(session, save.id, cfg)["summary"]["count"] == 2
    assert squad.squad_overview(session, other_save.id, cfg)["summary"]["count"] == 2


def test_cannot_read_other_saves_records(session, save, other_save, cfg):
    service.create_mapping(session, UID_MAPPING)
    import_table(session, save.id, table([row(1)]))
    pid = session.scalars(select(Player.id).where(Player.save_id == save.id)).first()
    with pytest.raises(NotFound):
        players.player_profile(session, other_save.id, pid, cfg)
    with pytest.raises(NotFound):
        decisions.create_decision(session, other_save.id, title="t", category="other", origin="independent",
                                  human_decision={"decision": "d"}, related_player_ids=[pid])
    documents.create_version(session, save.id, "squad_requirements", {"min_players_per_group": {"ST": 2}})
    assert documents.current(session, other_save.id, "squad_requirements") is None
