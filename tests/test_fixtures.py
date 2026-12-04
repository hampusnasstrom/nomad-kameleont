import json

import h5py
import xarray as xr


def test_fixture_events_and_references(kameleont_fixture_root):
    json_file = next(kameleont_fixture_root.glob('*/*.json'))
    library = json.loads(json_file.read_text())
    assert library['info_version'] == '0.2'
    for category, events in library['history'].items():
        assert events
        for event in events:
            path = kameleont_fixture_root / event['path']
            assert path.is_file()
            assert h5py.is_hdf5(path)
            with xr.open_dataset(path, engine='netcdf4') as dataset:
                assert dataset.attrs['type'] == category
                assert (
                    dataset.attrs['library_id'] == library['identifiers']['library_id']
                )
                assert all(
                    size <= (4 if dim in {'x', 'y'} else 32)
                    for dim, size in dataset.sizes.items()
                )
                original = dataset.attrs.get('original_data')
                if original:
                    references = [original] if isinstance(original, str) else original
                    for reference in references:
                        assert (
                            kameleont_fixture_root / reference.replace('\\', '/')
                        ).is_file()


def test_v1_fixture(kameleont_v1_root):
    library = json.loads(next(kameleont_v1_root.glob('*/*.json')).read_text())
    assert library['info_version'] == '1.0'
    assert library['layers'][0]['properties']['compositional']['elements']


def test_local_database_available_when_requested(local_kameleont_data):
    assert any(local_kameleont_data.glob('*/*.json'))
