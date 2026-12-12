"""File-level detection: hash, container type, encoding, delimiter.

No knowledge of Football Manager headers lives here. This layer only answers
"what kind of text file is this and how do I read it?".
"""

from __future__ import annotations

import csv
import hashlib
import io
from dataclasses import dataclass

from save_assistant.core.errors import UnsupportedFile, ValidationFailed
from save_assistant.core.i18n import tr

CANDIDATE_DELIMITERS = [",", ";", "\t", "|"]
# Tried in order when the file has no BOM. cp1252 is a last resort and always
# reported as a warning, because it accepts any byte sequence.
FALLBACK_ENCODINGS = ["utf-8", "cp1252"]


@dataclass(frozen=True)
class DecodedText:
    text: str
    encoding: str
    warnings: tuple[str, ...] = ()


@dataclass(frozen=True)
class TableData:
    header: list[str]
    rows: list[list[str]]  # rows exactly as read (cells as text)
    line_numbers: list[int]  # physical record number of each row (header = 1)
    delimiter: str
    # (line_number, problem) for rows whose shape does not match the header
    shape_problems: list[tuple[int, str]]


def sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def decode(content: bytes, encoding: str | None = None) -> DecodedText:
    if not content:
        raise ValidationFailed(tr("The file is empty."))
    if encoding:
        try:
            return DecodedText(content.decode(encoding), encoding)
        except (UnicodeDecodeError, LookupError) as exc:
            raise ValidationFailed(tr("Could not decode the file as {encoding}: {error}", encoding=encoding, error=exc)) from exc
    if content.startswith(b"\xef\xbb\xbf"):
        return DecodedText(content[3:].decode("utf-8"), "utf-8-sig")
    if content.startswith((b"\xff\xfe", b"\xfe\xff")):
        return DecodedText(content.decode("utf-16"), "utf-16")
    if b"\x00" in content[:4096]:
        raise UnsupportedFile(tr("The file looks binary (contains NUL bytes) and has no UTF-16 BOM."))
    try:
        return DecodedText(content.decode("utf-8"), "utf-8")
    except UnicodeDecodeError:
        text = content.decode("cp1252", errors="replace")
        return DecodedText(
            text,
            "cp1252",
            (tr("File is not valid UTF-8; decoded as cp1252. Check accented names."),),
        )


def container_type(text: str) -> str:
    head = text[:2048].lstrip().lower()
    if head.startswith("<!doctype html") or head.startswith("<html") or "<table" in head:
        return "html"
    return "delimited_text"


def detect_delimiter(text: str) -> str:
    sample = "\n".join(text.splitlines()[:50])
    try:
        return csv.Sniffer().sniff(sample, delimiters="".join(CANDIDATE_DELIMITERS)).delimiter
    except csv.Error:
        pass
    # Fallback: the candidate giving the most consistent column count (>1).
    best, best_score = None, 0
    lines = [ln for ln in sample.splitlines() if ln.strip()]
    for d in CANDIDATE_DELIMITERS:
        counts = [len(next(csv.reader([ln], delimiter=d))) for ln in lines]
        if not counts or counts[0] < 2:
            continue
        score = sum(1 for c in counts if c == counts[0])
        if score > best_score:
            best, best_score = d, score
    if best is None:
        raise UnsupportedFile(tr("Could not detect a column delimiter in the file."))
    return best


def read_table(text: str, delimiter: str | None = None) -> TableData:
    if container_type(text) == "html":
        raise UnsupportedFile(
            tr("This file is an HTML export. Only delimited text (CSV) is supported for now.")
        )
    delim = delimiter or detect_delimiter(text)
    reader = csv.reader(io.StringIO(text), delimiter=delim)
    all_rows = [row for row in reader]
    # Drop fully empty lines but remember line numbers (1-based, header = line 1).
    numbered = [(i + 1, r) for i, r in enumerate(all_rows) if any(c.strip() for c in r)]
    if not numbered:
        raise ValidationFailed(tr("The file contains no rows."))
    _, header = numbered[0]
    header = [h.strip() for h in header]
    problems: list[tuple[int, str]] = []
    if len(set(header)) != len(header):
        dupes = sorted({h for h in header if header.count(h) > 1})
        problems.append((1, tr("Duplicate header names: {names}", names=dupes)))
    if any(h == "" for h in header):
        problems.append((1, tr("Header contains empty column names.")))
    rows: list[list[str]] = []
    line_numbers: list[int] = []
    for line_no, row in numbered[1:]:
        line_numbers.append(line_no)
        if len(row) != len(header):
            problems.append(
                (line_no, tr("Row has {cells} cells but the header has {columns}.", cells=len(row), columns=len(header)))
            )
        rows.append(row)
    return TableData(
        header=header, rows=rows, line_numbers=line_numbers, delimiter=delim,
        shape_problems=problems,
    )
