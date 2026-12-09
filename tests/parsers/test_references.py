import json

import pytest
import structlog
import xarray as xr
from nomad.datamodel import Context, EntryArchive, EntryMetadata
from nomad.metainfo import MetainfoReferenceError
from nomad.utils import generate_entry_id

from nomad_kameleont.parsers import library_parser_entry_point, parser_entry_point
from nomad_kameleont.parsers.references import database_root, entry_reference
from nomad_kameleont.schema_packages.schema_package import KameleontProcess

UPLOAD_ID = 'upload'


class ArchiveContext(Context):
    def __init__(self):
        super().__init__()
        self.entries = {}

    @property
    def upload_id(self):
        return UPLOAD_ID

    def load_archive(self, entry_id, upload_id, installation_url):
        if entry_id not in self.entries:
            raise MetainfoReferenceError(f'Entry not yet available: {entry_id}')
        return self.entries[entry_id]


def parse_file(path, mainfile, parser, context):
    metadata = EntryMetadata(
        upload_id=UPLOAD_ID,
        mainfile=mainfile,
        entry_id=generate_entry_id(UPLOAD_ID, mainfile),
    )
    archive = EntryArchive(metadata=metadata, m_context=context)
    parser.load().parse(str(path), archive, structlog.get_logger())
    return archive


def reference(mainfile):
    return f'../upload/archive/{generate_entry_id(UPLOAD_ID, mainfile)}#/data'


@pytest.mark.parametrize('prefix', ['nested/database', ''])
def test_real_fixtures_resolve_across_entries(kameleont_fixture_root, prefix):
    context = ArchiveContext()
    prefix = f'{prefix}/' if prefix else ''
    library_path = next(kameleont_fixture_root.glob('*/*.json'))
    library_mainfile = f'{prefix}{library_path.relative_to(kameleont_fixture_root)}'
    library = parse_file(
        library_path, library_mainfile, library_parser_entry_point, context
    )
    events = library.m_to_dict()['data']['history']['measurements']
    event = next(item for item in events if item['name'] == 'xrf')
    dataset_path = kameleont_fixture_root / event['path']
    dataset_mainfile = f'{prefix}{event["path"]}'
    assert event['dataset'] == reference(dataset_mainfile)

    # References can be saved before either target archive exists.
    dataset = parse_file(dataset_path, dataset_mainfile, parser_entry_point, context)
    assert dataset.m_to_dict()['data']['library'] == reference(library_mainfile)
    context.entries[library.metadata.entry_id] = library
    context.entries[dataset.metadata.entry_id] = dataset
    library = EntryArchive.m_from_dict(library.m_to_dict(), m_context=context)
    dataset = EntryArchive.m_from_dict(dataset.m_to_dict(), m_context=context)
    source_event = next(
        item for item in library.data.history.measurements if item.name == 'xrf'
    )
    assert (
        source_event.dataset.m_resolved()
        is context.entries[dataset.metadata.entry_id].data
    )
    assert (
        dataset.data.library.m_resolved()
        is context.entries[library.metadata.entry_id].data
    )

    for layer in library.m_to_dict()['data']['layers']:
        for prop in layer['properties']:
            for determination in prop['determinations']:
                source = determination.get('source', '')
                if source.endswith('.knc'):
                    assert determination['source_reference'] == reference(
                        f'{prefix}{source}'
                    )
                else:
                    assert 'source_reference' not in determination

    derived_path = next(kameleont_fixture_root.rglob('*xrf_roi_results*.knc'))
    derived_mainfile = f'{prefix}{derived_path.relative_to(kameleont_fixture_root)}'
    derived = parse_file(derived_path, derived_mainfile, parser_entry_point, context)
    original = derived.data.original_data_paths[0]
    assert derived.m_to_dict()['data']['original_data'] == [
        reference(f'{prefix}{original}')
    ]
    assert (
        derived.data.original_data[0].m_resolved()
        is context.entries[dataset.metadata.entry_id].data
    )


def test_mixed_separators_and_missing_targets(tmp_path):
    root = tmp_path / 'library'
    root.mkdir()
    path = root / 'library.json'
    missing = r'library\measurements/missing.knc'
    path.write_text(
        json.dumps(
            {
                'info_version': '1.0',
                'identifiers': {'library_id': 'library'},
                'history': {'measurements': [{'path': missing}]},
                'layers': [
                    {
                        'properties': {
                            'physical': {
                                'size': [
                                    {'value': [1], 'source': missing},
                                    {'value': [2], 'source': 'supplier'},
                                ]
                            }
                        }
                    }
                ],
            }
        )
    )
    context = ArchiveContext()
    library = parse_file(
        path, 'prefix/library/library.json', library_parser_entry_point, context
    )
    data = library.m_to_dict()['data']
    expected = reference('prefix/library/measurements/missing.knc')
    assert data['history']['measurements'][0]['dataset'] == expected
    determinations = data['layers'][0]['properties'][0]['determinations']
    assert determinations[0]['source'] == missing
    assert determinations[0]['source_reference'] == expected
    assert determinations[1]['source'] == 'supplier'
    assert 'source_reference' not in determinations[1]
    with pytest.raises(MetainfoReferenceError):
        library.data.history.measurements[0].dataset.m_resolved()
    target = EntryArchive(data=KameleontProcess(), m_context=context)
    target_id = generate_entry_id(UPLOAD_ID, 'prefix/library/measurements/missing.knc')
    context.entries[target_id] = target
    assert library.data.history.measurements[0].dataset.m_resolved() is target.data


def test_original_data_paths_preserve_order_and_mixed_separators(tmp_path):
    path = tmp_path / 'derived.knc'
    xr.Dataset(
        attrs={
            'library_id': 'library',
            'type': 'derived_data',
            'original_data': r'library\measurements/one.knc,library/processes\two.knc',
        }
    ).to_netcdf(path, engine='netcdf4')
    archive = parse_file(
        path,
        'prefix/library/derived_data/derived.knc',
        parser_entry_point,
        ArchiveContext(),
    )
    data = archive.m_to_dict()['data']
    assert data['original_data_paths'] == [
        r'library\measurements/one.knc',
        r'library/processes\two.knc',
    ]
    assert data['original_data'] == [
        reference('prefix/library/measurements/one.knc'),
        reference('prefix/library/processes/two.knc'),
    ]


@pytest.mark.parametrize(
    'path',
    ['/outside.knc', '../outside.knc', r'library\..\outside.knc', 'C:/outside.knc'],
)
def test_invalid_paths_are_rejected(path):
    archive = EntryArchive(
        metadata=EntryMetadata(upload_id=UPLOAD_ID, mainfile='lib/a.json')
    )
    root = database_root(archive, 2, structlog.get_logger())
    assert entry_reference(archive, root, path, structlog.get_logger()) is None
