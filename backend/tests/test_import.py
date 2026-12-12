from datetime import date

import pytest
from sqlalchemy import select

from save_assistant.core.errors import Conflict, ValidationFailed
from save_assistant.ingestion import service
from save_assistant.persistence.models import IdentityReview, ImportIssue, Player, PlayerSnapshot
from tests.tokens import COMPOSITE_MAPPING, UID_MAPPING, import_table, row, table


@pytest.fixture
def uid_mapping(session):
    return service.create_mapping(session, UID_MAPPING)


def test_receive_profiles_without_mapping(session, save):
    batch, dup = service.receive(session, save.id, filename="t.csv", content=table([row(1)]),
                                 scope="own_squad", max_bytes=10**6)
    assert not dup and batch.status == "profiled" and batch.row_count == 1
    assert batch.profile["columns"][0]["header"] == "h_id"
    assert batch.report["candidate_mappings"] == []


def test_duplicate_upload_is_detected(session, save, uid_mapping):
    content = table([row(1)])
    import_table(session, save.id, content)
    batch, dup = service.receive(session, save.id, filename="again.csv", content=content,
                                 scope="own_squad", max_bytes=10**6)
    assert dup and batch.status == "imported"


def test_apply_accounts_for_every_row(session, save, uid_mapping):
    rows = [row(1), row(2, c="x"), row(3).replace("tok-3", ""), row(1), "short,row"]
    batch, _ = import_table(session, save.id, table(rows))
    rep = batch.report
    assert rep["rows_in_file"] == 5
    assert rep["imported"] + rep["rejected"] + rep["queued_for_review"] == 5
    assert rep["imported"] == 2  # tok-1 and tok-2 (bad stat stored as missing)
    assert rep["rejected"] == 3  # missing uid, duplicate in file, row shape
    snaps = session.scalars(select(PlayerSnapshot)).all()
    tok2 = next(s for s in snaps if s.raw["h_id"] == "tok-2")
    assert tok2.data["stat.c"] is None and tok2.raw["h_c"] == "x"
    codes = {i.code for i in session.scalars(select(ImportIssue))}
    assert {"not_a_number", "identity_missing", "duplicate_in_file", "row_shape"} <= codes


def test_reimport_matches_same_players(session, save, uid_mapping):
    import_table(session, save.id, table([row(1), row(2)]), day=date(2030, 1, 1))
    batch, _ = import_table(session, save.id, table([row(1, m=180), row(2, m=180)]), day=date(2030, 2, 1))
    assert batch.report["new_players"] == 0 and batch.report["matched_players"] == 2
    assert len(session.scalars(select(Player)).all()) == 2
    assert len(session.scalars(select(PlayerSnapshot)).all()) == 4  # history kept


def test_apply_requires_game_date_and_is_not_repeatable(session, save, uid_mapping):
    batch, _ = service.receive(session, save.id, filename="t.csv", content=table([row(1)]),
                               scope="own_squad", max_bytes=10**6)
    with pytest.raises(ValidationFailed):
        service.apply(session, save.id, batch.id)
    service.apply(session, save.id, batch.id, game_date=date(2030, 1, 1))
    with pytest.raises(Conflict):
        service.apply(session, save.id, batch.id, game_date=date(2030, 1, 1))


def test_mapping_versions(session):
    m1 = service.create_mapping(session, UID_MAPPING)
    m2 = service.create_mapping(session, UID_MAPPING)
    assert (m1.version, m2.version) == (1, 2) and not m1.is_active and m2.is_active


def test_unmapped_headers_reported(session, save, uid_mapping):
    content = table([row(1) + ",extra"], header="h_id,h_label,h_pos,h_m,h_c,h_r,h_a,h_w,h_end,h_comp,h_age,h_unmapped")
    batch, _ = import_table(session, save.id, content)
    assert batch.report["unmapped_headers"] == ["h_unmapped"]
    snap = session.scalars(select(PlayerSnapshot)).one()
    assert snap.raw["h_unmapped"] == "extra"  # raw source is never lost


def test_composite_identity_and_review(session, save):
    m = service.create_mapping(session, COMPOSITE_MAPPING)
    header = "h_label,h_d,h_c"
    import_table(session, save.id, table(["label-a,2000-01-01,1"], header), mapping_id=m.id)
    batch, _ = import_table(session, save.id, table(["label-a,2000-01-01,2", "Label-A,2001-05-05,3"], header),
                            mapping_id=m.id, day=date(2030, 2, 1))
    assert batch.report["matched_players"] == 1 and batch.report["queued_for_review"] == 1
    review = session.scalars(select(IdentityReview)).one()
    assert review.status == "open" and len(review.candidate_player_ids) == 1
    # Human says: different person
    service.resolve_review(session, save.id, review.id, player_id=None, create_new=True)
    assert len(session.scalars(select(Player)).all()) == 2
    # A third import with that second identity now matches without review
    batch3, _ = import_table(session, save.id, table(["Label-A,2001-05-05,4"], header),
                             mapping_id=m.id, day=date(2030, 3, 1))
    assert batch3.report["matched_players"] == 1 and batch3.report["queued_for_review"] == 0


def test_review_link_to_existing(session, save):
    m = service.create_mapping(session, COMPOSITE_MAPPING)
    header = "h_label,h_d,h_c"
    import_table(session, save.id, table(["label-a,2000-01-01,1"], header), mapping_id=m.id)
    import_table(session, save.id, table(["label-a,2000-01-02,1"], header), mapping_id=m.id, day=date(2030, 2, 1))
    review = session.scalars(select(IdentityReview)).one()
    service.resolve_review(session, save.id, review.id, player_id=review.candidate_player_ids[0], create_new=False)
    assert len(session.scalars(select(Player)).all()) == 1
    assert len(session.scalars(select(PlayerSnapshot)).all()) == 2
