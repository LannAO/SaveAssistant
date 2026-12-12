"""Command line entry points.

  python -m save_assistant.cli profile EXPORT.csv [--out docs/data/schemas/x.md]
      Read a real export and write a schema document (headers, observed value
      kinds, symbols, samples). Use it to write a mapping from real data.

  python -m save_assistant.cli serve [--host 127.0.0.1] [--port 8000]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from save_assistant.ingestion import files
from save_assistant.ingestion.profile import profile_table


def schema_markdown(path: Path, encoding: str | None = None, delimiter: str | None = None) -> str:
    content = path.read_bytes()
    decoded = files.decode(content, encoding)
    table = files.read_table(decoded.text, delimiter)
    prof = profile_table(table.header, table.rows)
    lines = [
        f"# Schema: {path.name}",
        "",
        "Generated from a real export by `save_assistant.cli profile`. Fill in the",
        "**Meaning** column and the export notes by hand before writing a mapping.",
        "",
        "## Export notes",
        "",
        "- FM27 view / screen: _(fill in)_",
        "- FM language: _(fill in)_",
        "- In-game date: _(fill in)_",
        "",
        "## File",
        "",
        f"- SHA-256: `{files.sha256(content)}`",
        f"- Encoding: `{decoded.encoding}`" + (f" ({'; '.join(decoded.warnings)})" if decoded.warnings else ""),
        f"- Delimiter: `{table.delimiter!r}`",
        f"- Data rows: {prof['row_count']}, columns: {prof['column_count']}",
        f"- Shape problems: {len(table.shape_problems)}",
        "",
        "## Columns",
        "",
        "| # | Header | Non-empty | Observed kinds | Symbols | Samples | Meaning |",
        "|---|---|---|---|---|---|---|",
    ]
    for c in prof["columns"]:
        kinds = ", ".join(f"{k}:{v}" for k, v in sorted(c["kinds"].items()))
        samples = " · ".join(f"`{s}`" for s in c["sample_values"])
        symbols = " ".join(f"`{s}`" for s in c["symbols_seen"])
        lines.append(f"| {c['index']} | `{c['header']}` | {c['non_empty']} | {kinds} | {symbols} | {samples} | |")
    if table.shape_problems:
        lines += ["", "## Shape problems", ""]
        lines += [f"- line {ln}: {msg}" for ln, msg in table.shape_problems[:50]]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="save_assistant")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("profile", help="Document the schema of a real export")
    p.add_argument("path", type=Path)
    p.add_argument("--out", type=Path)
    p.add_argument("--encoding")
    p.add_argument("--delimiter")
    s = sub.add_parser("serve", help="Run the API server")
    s.add_argument("--host", default="127.0.0.1")
    s.add_argument("--port", type=int, default=8000)
    args = parser.parse_args(argv)
    if args.cmd == "profile":
        md = schema_markdown(args.path, args.encoding, args.delimiter)
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(md, encoding="utf-8")
            print(f"Wrote {args.out}")
        else:
            sys.stdout.write(md)
        return 0
    if args.cmd == "serve":
        import uvicorn

        from save_assistant.api.app import create_app

        uvicorn.run(create_app(), host=args.host, port=args.port)
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
