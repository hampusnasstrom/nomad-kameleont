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
from nomad_kameleont.schema_packages.schema_package import (
    DATASET_CLASSES,
    KameleontThermalEvaporation,
)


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
    files = [
        f for f in sorted(kameleont_fixture_root.rglob('*.knc')) if 'pvd' not in f.name
    ]
    assert files
    for path in files:
        before = hashlib.sha256(path.read_bytes()).digest()
        data = parse_file(path, kameleont_fixture_root).data
        assert type(data) is DATASET_CLASSES[path.parent.name]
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
    xr.Dataset(attrs={'type': 'processes', 'comments': '{invalid'}).to_netcdf(
        path, engine='netcdf4'
    )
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


def test_pvd_process_becomes_thermal_evaporation(kameleont_fixture_root):
    path = next(kameleont_fixture_root.rglob('*pvd_evaporation*.knc'))
    data = parse_file(path, kameleont_fixture_root).data
    assert isinstance(data, KameleontThermalEvaporation)
    assert data.type == 'processes'
    assert data.coordinates
    assert [step.name for step in data.steps] == ['pre']
    first = data.steps[0]
    assert [source.name for source in first.sources] == [
        'CsBr',
        'CsI',
        'PbI2',
        'PbBr2',
    ]
    for step in data.steps:
        temperature = step.sources[0].vapor_source.temperature
        assert len(temperature.value) == len(temperature.time)
        assert len(step.environment.pressure.value) == len(temperature.time)
        assert step.sample_parameters[0].substrate_temperature.value is not None
    # Steps partition the time axis: boundaries are shared, not overlapping.
    starts = [step.sources[0].vapor_source.temperature.time[0] for step in data.steps]
    assert starts == sorted(starts)


def test_non_pvd_process_stays_generic(kameleont_fixture_root):
    path = next(kameleont_fixture_root.rglob('*annealing*.knc'))
    data = parse_file(path, kameleont_fixture_root).data
    assert type(data) is DATASET_CLASSES['processes']


def synthetic_pvd_arrays(shutter):
    n = len(shutter)
    data = {
        'time': np.arange(n) - 5,
        'substrate_pv': np.full(n, 30.0),
        'substrate_tsp': np.full(n, 50.0),
        'vacuum_pressure2': np.full(n, 1e-6),
        'qcm1_filmnam_1': np.array([1]),
        'qcm1_filmnam_2': np.array([4]),
        'qcm2_filmnam_1': np.array([3]),
        'qcm2_filmnam_2': np.array([2]),
    }
    for qcm in ('qcm1_shtsrc_1', 'qcm1_shtsrc_2', 'qcm2_shtsrc_1', 'qcm2_shtsrc_2'):
        data[qcm] = np.zeros(n)
    # CsBr (film 3) is monitored by qcm2_1.
    data['qcm2_shtsrc_1'] = np.asarray(shutter, dtype=float)
    for number, material in {1: 'csbr'}.items():
        for suffix in ('pv', 'tsp', 't', 'aout'):
            data[f'{number}_-_{material}_{suffix}'] = np.full(n, 2.0)
    return data


def test_build_steps_splits_at_shutter_switches():
    from nomad_kameleont.parsers.pvd import build_steps

    shutter = [0] * 20 + [1] * 30 + [0] * 10
    steps = build_steps(
        synthetic_pvd_arrays(shutter), {1: 'CsBr'}, structlog.get_logger()
    )
    assert [s.name for s in steps] == ['pre', 'deposition 1', 'post']
    assert [s.creates_new_thin_film for s in steps] == [False, True, False]
    assert [s.duration.magnitude for s in steps] == [20, 30, 9]
    flux = steps[1].sources[0].impinging_flux[0]
    assert len(flux.value) == steps[1].duration.magnitude
    assert flux.value[0].magnitude == pytest.approx(2e-6)
    temperature = steps[1].sources[0].vapor_source.temperature
    assert temperature.value[0].magnitude == pytest.approx(275.15)
    assert steps[1].environment.pressure.value[0].magnitude == pytest.approx(1e-4)


def test_build_steps_without_matching_qcm_gives_single_step():
    from nomad_kameleont.parsers.pvd import build_steps

    data = synthetic_pvd_arrays([0] * 10)
    data = {k.replace('csbr', 'xyz'): v for k, v in data.items()}
    steps = build_steps(data, {1: 'XYZ'}, structlog.get_logger())
    assert len(steps) == 1


def test_local_pvd_files_have_depositions(local_kameleont_data):
    files = sorted(local_kameleont_data.glob('*/processes/*pvd*.knc'))
    assert files
    for path in files:
        data = parse_file(path, local_kameleont_data).data
        assert any(step.creates_new_thin_film for step in data.steps)


def test_build_steps_ignores_transient_shutter_and_missing_channels():
    from nomad_kameleont.parsers.pvd import build_steps

    shutter = [0] * 10 + [0.28] * 5 + [0] * 10 + [1] * 10
    data = synthetic_pvd_arrays(shutter)
    del data['qcm1_filmnam_1']
    steps = build_steps(data, {1: 'CsBr', 2: 'Unknown'}, structlog.get_logger())
    assert [s.name for s in steps] == ['pre', 'deposition 1']
    assert steps[0].sources[0].vapor_source.power is None
