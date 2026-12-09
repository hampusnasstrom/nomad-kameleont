import json

import pytest
import structlog
from nomad.datamodel import EntryArchive, EntryMetadata

from nomad_kameleont.parsers import library_parser_entry_point
from nomad_kameleont.schema_packages.schema_package import KameleontLibrary


def parse_file(path):
    parser = library_parser_entry_point.load()
    archive = EntryArchive(metadata=EntryMetadata(entry_name='test.archive.json'))
    parser.parse(str(path), archive, structlog.get_logger())
    return archive


def test_real_02_fixture(kameleont_fixture_root):
    file = next(kameleont_fixture_root.glob('*/*.json'))
    archive = parse_file(file)
    assert isinstance(archive.data, KameleontLibrary)
    assert archive.data.info_version == '0.2'
    assert archive.data.identifiers.library_id == 'hzb_20210810_eoi_4015-01'
    assert archive.data.history.measurements[0].datetime is not None
    substrate = archive.data.layers[0]
    elements = next(prop for prop in substrate.properties if prop.name == 'elements')
    assert elements.determinations[0].value == {'items': ['Si', 'O']}
    composition = archive.data.layers[1].properties
    bromine = next(
        prop
        for prop in composition
        if prop.name == 'atomic_percent' and prop.sub_key == 'Br'
    )
    assert bromine.determinations[0].kind == 'range'
    assert bromine.determinations[0].source.endswith('.knc')
    archive.data.normalize(archive, structlog.get_logger())
    assert 'Si' in archive.results.material.elements
    assert 'Br' in archive.results.material.elements
    assert archive.data.event_count == len(
        list(kameleont_fixture_root.glob('*/*/*.knc'))
    )


def test_v1_fixture(kameleont_v1_root):
    file = next(kameleont_v1_root.glob('*/*.json'))
    data = parse_file(file).data
    assert data.info_version == '1.0'
    assert data.identifiers.creation_datetime.isoformat().startswith('2021-08-10')
    assert data.layers[0].properties[0].determinations[0].kind == 'list'


def test_matcher_and_unknown_version(tmp_path):
    parser = library_parser_entry_point.load()
    path = tmp_path / 'library.json'
    path.write_text(
        json.dumps({'info_version': '0.1', 'identifiers': {'library_id': 'test'}})
    )
    assert parser.is_mainfile(
        str(path), 'application/json', path.read_bytes(), path.read_text()
    )
    with pytest.raises(ValueError, match='Unsupported Kameleont library info_version'):
        parse_file(path)
    path.write_text(json.dumps({'unrelated': True}))
    assert not parser.is_mainfile(
        str(path), 'application/json', path.read_bytes(), path.read_text()
    )


def test_optional_fields_and_nested_review(tmp_path):
    path = tmp_path / 'library.json'
    path.write_text(
        json.dumps(
            {
                'info_version': '1.0',
                'identifiers': {'library_id': 'test'},
                'review': {'comments': [[], [{'comment': 'ok', 'author': 'a'}]]},
            }
        )
    )
    data = parse_file(path).data
    assert data.identifiers.library_id == 'test'
    assert data.review.comments[0].comment == 'ok'
    assert not data.layers


def test_v1_history_and_numeric_list(tmp_path):
    path = tmp_path / 'library.json'
    path.write_text(
        json.dumps(
            {
                'info_version': '1.0',
                'identifiers': {'library_id': 'test'},
                'history': {
                    'measurements': [
                        {
                            'name': 'xrf',
                            'datetime': '2021-01-02T03:04:05',
                            'path': 'x.knc',
                        }
                    ]
                },
                'layers': [
                    {
                        'properties': {
                            'structural': {
                                'indices': [{'value': [1, 2], 'source': 'supplier'}]
                            }
                        }
                    }
                ],
            }
        )
    )
    data = parse_file(path).data
    assert data.history.measurements[0].datetime.isoformat().startswith('2021-01-02')
    assert data.layers[0].properties[0].determinations[0].value == {'items': [1, 2]}


def test_library_is_combinatorial_library(kameleont_fixture_root):
    from nomad_material_processing.combinatorial import CombinatorialLibrary

    assert issubclass(KameleontLibrary, CombinatorialLibrary)
    archive = parse_file(next(kameleont_fixture_root.glob('*/*.json')))
    data = archive.data
    data.normalize(archive, structlog.get_logger())
    assert data.lab_id == data.identifiers.library_id
    assert data.name in (data.identifiers.library_name, data.identifiers.library_id)
    assert data.datetime == data.identifiers.creation_datetime


def test_normalize_without_main_author_skips_plot(kameleont_fixture_root):
    archive = parse_file(next(kameleont_fixture_root.glob('*/*.json')))
    archive.data.normalize(archive, structlog.get_logger())
    assert archive.data.figures == []
