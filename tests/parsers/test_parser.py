import logging

from nomad.datamodel import EntryArchive

from nomad_kameleont.parsers import parser_entry_point
from nomad_kameleont.parsers.parser import KameleontParser


def test_entry_point_loads():
    assert isinstance(parser_entry_point.load(), KameleontParser)


def test_parse_file():
    parser = KameleontParser()
    parser.parse('test.knc', EntryArchive(), logging.getLogger())
