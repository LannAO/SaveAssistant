from save_assistant.cli import main, schema_markdown
from tests.tokens import row, table


def test_profile_markdown(tmp_path):
    p = tmp_path / "t.csv"
    p.write_bytes(table([row(1), row(2, c="-")]))
    md = schema_markdown(p)
    assert "| 0 | `h_id` | 2 |" in md and "`-`" in md
    out = tmp_path / "out.md"
    assert main(["profile", str(p), "--out", str(out)]) == 0 and out.read_text() == md
