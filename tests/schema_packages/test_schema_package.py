from unittest.mock import Mock, call

import structlog
from nomad.datamodel import EntryArchive, EntryMetadata
from nomad.datamodel.results import Material, Results

from nomad_kameleont.schema_packages.schema_package import (
    HistoryEvent,
    KameleontLibrary,
    LayerProperty,
    LibraryComment,
    LibraryHistory,
    LibraryIdentifiers,
    LibraryLayer,
    LibraryRating,
    LibraryReview,
    PropertyDetermination,
)


def test_schema_package_loads():
    from nomad_kameleont.schema_packages import schema_package_entry_point

    assert schema_package_entry_point.load() is not None


def test_library_structure_serializes():
    reference = '../upload/archive/example#/data'
    library = KameleontLibrary(
        info_version='0.2',
        identifiers=LibraryIdentifiers(
            library_id='test', creation_datetime='2021-08-10T11:26:48'
        ),
        history=LibraryHistory(
            measurements=[
                HistoryEvent(
                    type='measurements',
                    name='xrf',
                    datetime='2021-11-26T16:02:40',
                    path='test/measurements/xrf.knc',
                    dataset=reference,
                )
            ]
        ),
        layers=[
            LibraryLayer(
                id=0,
                name='substrate',
                position=0,
                properties=[
                    LayerProperty(
                        group='physical',
                        name='thickness',
                        determinations=[
                            PropertyDetermination(
                                kind='range',
                                value_low=1.0,
                                value_high=2.0,
                                unit='mm',
                                source='supplier',
                            )
                        ],
                    ),
                    LayerProperty(
                        group='compositional',
                        name='atomic_percent',
                        sub_key='Si',
                        determinations=[
                            PropertyDetermination(
                                value_low=10.0,
                                value_high=20.0,
                                source='test/measurements/xrf.knc',
                                source_reference=reference,
                            )
                        ],
                    ),
                    LayerProperty(
                        group='compositional',
                        name='elements',
                        determinations=[
                            PropertyDetermination(
                                kind='list', value={'items': ['Si', 1]}
                            )
                        ],
                    ),
                ],
            )
        ],
        review=LibraryReview(
            comments=[LibraryComment(comment='Example', author='user')],
            ratings=[LibraryRating(rating=4, comment='Good')],
        ),
    )
    serialized = library.m_to_dict()
    assert serialized['history']['measurements'][0]['dataset'] == reference
    properties = serialized['layers'][0]['properties']
    assert properties[0]['determinations'][0]['source'] == 'supplier'
    assert properties[1]['determinations'][0]['source_reference'] == reference
    assert properties[2]['determinations'][0]['value'] == {'items': ['Si', 1]}
    restored = KameleontLibrary.m_from_dict(serialized)
    assert restored.m_to_dict() == serialized


def test_normalize_elements_preserves_existing_and_is_idempotent():
    data = KameleontLibrary(
        layers=[
            LibraryLayer(
                properties=[
                    LayerProperty(
                        group='compositional',
                        name='elements',
                        determinations=[
                            PropertyDetermination(value={'items': ['Si', 'O']})
                        ],
                    ),
                    LayerProperty(
                        group='compositional',
                        name='atomic_percent',
                        sub_key='Pb',
                        determinations=[PropertyDetermination(value_low=1)],
                    ),
                    LayerProperty(
                        group='physical',
                        name='elements',
                        determinations=[PropertyDetermination(value={'items': ['Au']})],
                    ),
                ]
            )
        ]
    )
    archive = EntryArchive(
        data=data,
        metadata=EntryMetadata(entry_name='test.archive.json'),
        results=Results(material=Material(elements=['C'])),
    )
    data.normalize(archive, structlog.get_logger())
    assert archive.results.material.elements == ['C', 'O', 'Pb', 'Si']
    data.normalize(archive, structlog.get_logger())
    assert archive.results.material.elements == ['C', 'O', 'Pb', 'Si']


def test_normalize_invalid_elements_logs_warning():
    data = KameleontLibrary(
        layers=[
            LibraryLayer(
                properties=[
                    LayerProperty(
                        group='compositional',
                        name='elements',
                        determinations=[
                            PropertyDetermination(value={'items': ['Si', 'invalid']})
                        ],
                    ),
                    LayerProperty(
                        group='compositional',
                        name='atomic_percent',
                        sub_key='invalid',
                        determinations=[PropertyDetermination(value_low=1)],
                    ),
                ]
            )
        ]
    )
    archive = EntryArchive(
        data=data, metadata=EntryMetadata(entry_name='test.archive.json')
    )
    logger = Mock()
    data.normalize(archive, logger)
    assert archive.results.material.elements == ['Si']
    assert logger.warning.call_args_list == [
        call('Invalid element symbol', element='invalid'),
        call('Invalid element symbol', element='invalid'),
    ]


def test_normalize_no_elements_does_not_create_material():
    archive = EntryArchive(
        data=KameleontLibrary(), metadata=EntryMetadata(entry_name='test.archive.json')
    )
    archive.data.normalize(archive, structlog.get_logger())
    assert archive.results.material is None
