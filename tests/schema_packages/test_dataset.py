import hashlib

import numpy as np
import pytest
import structlog
from nomad.datamodel import EntryArchive, EntryMetadata
from nomad.datamodel.hdf5 import HDF5Reference, match_hdf5_reference

from nomad_kameleont.schema_packages.schema_package import (
    DATASET_CLASSES,
    DatasetArray,
    DatasetAttribute,
    LibraryComment,
    LibraryRating,
)


@pytest.mark.parametrize('kind', ['processes', 'measurements', 'derived_data'])
def test_dataset_serialization(kind):
    source = '/uploads/test-upload/raw/library/measurement.knc#/intensity'
    cls = DATASET_CLASSES[kind]
    data = cls(
        library_id='library',
        name='xrf',
        datetime='2021-11-26T16:02:40',
        operator='operator',
        importing_user='user',
        comments=[LibraryComment(comment='comment', author='operator')],
        ratings=[LibraryRating(rating=4)],
        original_data=['../upload/archive/source#/data'],
        original_data_paths=['library/processes/source.knc'],
        attributes=[DatasetAttribute(name='temperature', value={'value': 293})],
        coordinates=[
            DatasetArray(
                name='x', dimensions=['x'], shape=[4], dtype='float64', values=source
            )
        ],
        data_arrays=[
            DatasetArray(
                name='intensity',
                long_name='Intensity',
                unit='counts',
                dimensions=['x', 'y'],
                shape=[4, 4],
                dtype='int32',
                values=source,
            )
        ],
    )
    serialized = data.m_to_dict()
    assert serialized['data_arrays'][0]['values'] == source
    assert serialized['original_data'] == ['../upload/archive/source#/data']
    assert serialized['attributes'][0]['value'] == {'value': 293}
    assert cls.m_from_dict(serialized).m_to_dict() == serialized


def test_raw_hdf5_reference_reads_fixture_without_modifying_it(
    kameleont_fixture_root, monkeypatch
):
    path = next(kameleont_fixture_root.glob('*/measurements/*xrf*.knc'))
    relative_path = path.relative_to(kameleont_fixture_root).as_posix()
    reference = f'/uploads/test-upload/raw/{relative_path}#/intensity'
    before = hashlib.sha256(path.read_bytes()).digest()

    class RawFiles:
        def raw_file(self, name, mode):
            return (kameleont_fixture_root / name).open(mode)

    def get_upload_files(archive, path):
        parsed = match_hdf5_reference(path)
        assert parsed['upload_id'] == archive.metadata.upload_id
        return parsed['file_id'], parsed['path'], RawFiles()

    monkeypatch.setattr(HDF5Reference, '_get_upload_files', get_upload_files)
    archive = EntryArchive(metadata=EntryMetadata(upload_id='test-upload'))
    values = HDF5Reference.read_dataset(archive, reference)
    assert isinstance(values, np.ndarray)
    assert values.shape == (4, 4, 32)
    assert hashlib.sha256(path.read_bytes()).digest() == before
    assert DatasetArray(values=reference).m_to_dict()['values'] == reference


def test_h5web_annotation_points_to_reference():
    annotation = DatasetArray.m_def.m_get_annotation('h5web')
    assert annotation.signal == 'values'


def test_dataset_classes_inherit_from_base_sections():
    from nomad.datamodel.metainfo.basesections.v2 import (
        Analysis,
        Measurement,
        Process,
    )

    assert issubclass(DATASET_CLASSES['processes'], Process)
    assert issubclass(DATASET_CLASSES['measurements'], Measurement)
    assert issubclass(DATASET_CLASSES['derived_data'], Analysis)


def _normalized(kind, **kwargs):
    archive = EntryArchive(metadata=EntryMetadata(entry_name='test.archive.json'))
    archive.data = DATASET_CLASSES[kind](
        name='dataset',
        comments=[LibraryComment(comment='first'), LibraryComment(comment='second')],
        **kwargs,
    )
    archive.data.normalize(archive, structlog.get_logger())
    return archive.data


@pytest.mark.parametrize('kind', ['processes', 'measurements'])
def test_normalize_maps_comments_to_description(kind):
    data = _normalized(kind)
    assert data.type == kind
    assert data.description == 'first\nsecond'


def test_normalize_analysis_inputs_from_original_data():
    from nomad_kameleont.schema_packages.schema_package import KameleontProcess

    source = KameleontProcess(name='source')
    data = _normalized('derived_data', original_data=[source])
    assert [i.reference for i in data.inputs] == [source]


def test_legacy_dataset_section_still_loads():
    from nomad_kameleont.schema_packages.schema_package import KameleontDataset

    data = KameleontDataset(type='processes', name='old')
    assert KameleontDataset.m_from_dict(data.m_to_dict()).name == 'old'
