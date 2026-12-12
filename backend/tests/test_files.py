import pytest

from save_assistant.core.errors import UnsupportedFile, ValidationFailed
from save_assistant.ingestion import files


def test_empty_file_rejected():
    with pytest.raises(ValidationFailed):
        files.decode(b"")


def test_binary_rejected():
    with pytest.raises(UnsupportedFile):
        files.decode(b"\x00\x01\x02abc")


def test_bom_encodings():
    assert files.decode("﻿a,b\n1,2".encode()).encoding == "utf-8-sig"
    assert files.decode("a;b\n1;2".encode("utf-16")).encoding == "utf-16"


def test_cp1252_fallback_warns():
    d = files.decode("a,b\n\xe9,1".encode("cp1252"))
    assert d.encoding == "cp1252" and d.warnings


@pytest.mark.parametrize("delim", [",", ";", "\t", "|"])
def test_delimiter_detection(delim):
    text = delim.join(["a", "b", "c"]) + "\n" + delim.join(["1", "2", "3"]) + "\n"
    t = files.read_table(text)
    assert t.delimiter == delim and t.header == ["a", "b", "c"] and t.rows == [["1", "2", "3"]]


def test_shape_problems_and_line_numbers():
    t = files.read_table("a,b\n1,2\n\n3\n4,5\n")
    assert t.line_numbers == [2, 4, 5]
    assert t.shape_problems == [(4, "Row has 1 cells but the header has 2.")]


def test_duplicate_header_reported():
    t = files.read_table("a,a\n1,2\n")
    assert t.shape_problems and t.shape_problems[0][0] == 1


def test_html_not_supported():
    with pytest.raises(UnsupportedFile):
        files.read_table("<html><table><tr><td>x</td></tr></table></html>")
