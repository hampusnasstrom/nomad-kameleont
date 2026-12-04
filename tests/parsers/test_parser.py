import hashlib
import json

import h5py
import numpy as np
import pytest
import structlog
import xarray as xr
from nomad.datamodel import EntryArchive, EntryMetadata
from nomad.datamodel.hdf5 import HDF5Reference, match_hdf5_reference
from xarray.backends.netCDF4_ import NetCDF4ArrayWrapper

from nomad_kameleont.parsers import parser_entry_point
from nomad_kameleont.parsers.parser import KameleontParser
from nomad_kameleont.schema_packages.schema_package import KameleontDataset


def parse_file(path, root):
    archive = EntryArchive(
        metadata=EntryMetadata(
            upload_id='test-upload', mainfile=path.relative_to(root).as_posix()
        )
    )
    parser_entry_point.load().parse(str(path), archive, structlog.get_logger())
    return archive


def test_entry_point_and_matcher():
    parser = parser_entry_point.load()
    assert isinstance(parser, KameleontParser)
    assert parser.is_mainfile('folder/test.knc', 'application/octet-stream', b'', '')
    assert not parser.is_mainfile('folder/test.h5', 'application/octet-stream', b'', '')


def test_all_fixtures_without_reading_arrays(kameleont_fixture_root, monkeypatch):
    def forbid_read(*args, **kwargs):
        raise AssertionError('The parser must not read array values')

    monkeypatch.setattr(NetCDF4ArrayWrapper, '__getitem__', forbid_read)
    files = sorted(kameleont_fixture_root.rglob('*.knc'))
    assert files
    for path in files:
        before = hashlib.sha256(path.read_bytes()).digest()
        data = parse_file(path, kameleont_fixture_root).data
        assert isinstance(data, KameleontDataset)
        assert data.type == path.parent.name
        assert data.library_id == path.parent.parent.name
        assert data.datetime is not None
        assert data.coordinates
        assert data.data_arrays
        with h5py.File(path, 'r') as raw:
            for array in [*data.coordinates, *data.data_arrays]:
                assert array.values == (
                    f'/uploads/test-upload/raw/{path.relative_to(kameleont_fixture_root).as_posix()}'
                    f'#/{array.name}'
                )
                assert tuple(array.shape) == raw[array.name].shape
        assert hashlib.sha256(path.read_bytes()).digest() == before


def test_auxiliary_coordinates_and_metadata(kameleont_fixture_root):
    path = next(kameleont_fixture_root.rglob('*uv-vis*.knc'))
    data = parse_file(path, kameleont_fixture_root).data
    coordinates = {item.name: item for item in data.coordinates}
    assert 'reflection_bright' in coordinates
    array = next(item for item in data.data_arrays if item.name == 'raw_reflectance')
    assert list(array.dimensions) == ['x', 'y', 'wavelength']
    assert list(array.shape) == [4, 4, 32]
    assert array.dtype == 'float64'
    assert array.long_name == 'Raw reflectance intensity'
    assert next(
        a.m_to_dict()['value'] for a in array.attributes if a.name == 'no_aver'
    ) == {'value': 10}
    assert data.comments[0].datetime is not None
    assert data.m_to_dict()['data_arrays'][0]['values'].startswith('/uploads/')


def test_generated_reference_reads_raw_array(kameleont_fixture_root, monkeypatch):
    path = next(kameleont_fixture_root.rglob('*xrf*.knc'))
    archive = parse_file(path, kameleont_fixture_root)
    array = archive.data.data_arrays[0]

    class RawFiles:
        def raw_file(self, name, mode):
            return (kameleont_fixture_root / name).open(mode)

    def get_upload_files(archive, reference):
        parsed = match_hdf5_reference(reference)
        assert parsed['upload_id'] == archive.metadata.upload_id
        return parsed['file_id'], parsed['path'], RawFiles()

    monkeypatch.setattr(HDF5Reference, '_get_upload_files', get_upload_files)
    values = HDF5Reference.read_dataset(archive, array.values)
    with h5py.File(path, 'r') as raw:
        np.testing.assert_equal(values, raw[array.name][()])


def test_review_and_original_paths(tmp_path):
    path = tmp_path / 'review.knc'
    rating = 4
    dataset = xr.Dataset(
        {'values': ('x', [1, 2])},
        attrs={
            'type': 'derived_data',
            'library_id': 'lib',
            'datetime': '2021-11-26T16:02:40.123456',
            'comments': json.dumps(
                [{'comment': 'ok', 'datetime': '2021-01-02T03:04:05.123456'}]
            ),
            'ratings': json.dumps([{'rating': rating, 'author': 'a'}]),
            'original_data': 'lib/a.knc, lib/b.knc',
            'numbers': np.array([1, 2], dtype=np.int32),
        },
    )
    dataset.to_netcdf(path, engine='netcdf4')
    data = parse_file(path, tmp_path).data
    assert data.datetime.isoformat().startswith('2021-11-26T16:02:40.123456')
    assert data.comments[0].comment == 'ok'
    assert (
        data.comments[0].datetime.isoformat().startswith('2021-01-02T03:04:05.123456')
    )
    assert data.ratings[0].rating == rating
    assert list(data.original_data_paths) == ['lib/a.knc', 'lib/b.knc']
    assert next(
        a.m_to_dict()['value'] for a in data.attributes if a.name == 'numbers'
    ) == {'value': [1, 2]}


def test_invalid_review_fails(tmp_path):
    path = tmp_path / 'invalid-review.knc'
    xr.Dataset(attrs={'comments': '{invalid'}).to_netcdf(path, engine='netcdf4')
    with pytest.raises(json.JSONDecodeError):
        parse_file(path, tmp_path)


@pytest.mark.parametrize('content', [b'', b'not an hdf5 file', b'\x89HDF\r\n\x1a\n'])
def test_invalid_files_fail_explicitly(tmp_path, content):
    path = tmp_path / 'broken.knc'
    path.write_bytes(content)
    with pytest.raises((ValueError, OSError)):
        parse_file(path, tmp_path)


def test_missing_metadata_fails(kameleont_fixture_root):
    path = next(kameleont_fixture_root.rglob('*.knc'))
    with pytest.raises(ValueError, match='upload_id and mainfile'):
        parser_entry_point.load().parse(
            str(path), EntryArchive(), structlog.get_logger()
        )


def test_dataset_entry_type(kameleont_fixture_root):
    path = next(kameleont_fixture_root.rglob('*uv-vis*.knc'))
    archive = parse_file(path, kameleont_fixture_root)
    archive.data.normalize(archive, structlog.get_logger())
    assert archive.metadata.entry_type == 'Kameleont dataset'
