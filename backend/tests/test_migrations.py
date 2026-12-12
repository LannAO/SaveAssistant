from alembic import command
from alembic.config import Config
from sqlalchemy import inspect

from save_assistant.core.db import Base, make_engine
from save_assistant.persistence import models  # noqa: F401


def test_upgrade_downgrade_and_model_parity(tmp_path):
    url = f"sqlite:///{tmp_path / 'm.db'}"
    cfg = Config("alembic.ini")
    cfg.set_main_option("sqlalchemy.url", url)
    command.upgrade(cfg, "head")
    tables = set(inspect(make_engine(url)).get_table_names()) - {"alembic_version"}
    assert tables == set(Base.metadata.tables)
    command.downgrade(cfg, "base")
    assert set(inspect(make_engine(url)).get_table_names()) - {"alembic_version"} == set()
