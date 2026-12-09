from ase.data import atomic_numbers
from nomad.datamodel.data import ArchiveSection, EntryData
from nomad.datamodel.hdf5 import HDF5Reference
from nomad.datamodel.metainfo.annotations import H5WebAnnotation
from nomad.datamodel.metainfo.basesections.v2 import (
    Analysis,
    Measurement,
    Process,
    SectionReference,
)
from nomad.datamodel.results import Material, Results
from nomad.metainfo import (
    JSON,
    Datetime,
    MEnum,
    Quantity,
    SchemaPackage,
    Section,
    SubSection,
)
from nomad_material_processing.combinatorial import CombinatorialLibrary
from nomad_material_processing.vapor_deposition.pvd.thermal import ThermalEvaporation

m_package = SchemaPackage()


class LibraryIdentifiers(ArchiveSection):
    library_id = Quantity(type=str)
    library_name = Quantity(type=str)
    owner = Quantity(type=str)
    institute = Quantity(type=str)
    creation_datetime = Quantity(
        type=Datetime,
        description='Creation time, from creation_datetime (0.2) or creation_date (1.0).',
    )
    parent = Quantity(type=str, description='Parent library ID, if present.')
    children = Quantity(type=str, shape=['*'], description='Child library IDs.')


class HistoryEvent(ArchiveSection):
    type = Quantity(type=str, description='Process, measurement, or derived data.')
    name = Quantity(type=str)
    datetime = Quantity(
        type=Datetime, description='Event time, from time (0.2) or datetime (1.0).'
    )
    path = Quantity(type=str, description='Original database-relative path.')
    dataset = Quantity(
        type=EntryData,
        description='NOMAD reference to the dataset entry, when resolved.',
    )


class LibraryHistory(ArchiveSection):
    processes = SubSection(section_def=HistoryEvent, repeats=True)
    measurements = SubSection(section_def=HistoryEvent, repeats=True)
    derived_data = SubSection(section_def=HistoryEvent, repeats=True)


class PropertyDetermination(ArchiveSection):
    kind = Quantity(type=MEnum('range', 'list'))
    value_low = Quantity(type=float)
    value_high = Quantity(type=float)
    value = Quantity(
        type=JSON,
        description='Discrete values as {"items": [...]}, preserving strings and integers.',
    )
    unit = Quantity(type=str, description='Unit as recorded in the source.')
    source = Quantity(type=str, description='Original source path or free text.')
    source_reference = Quantity(
        type=EntryData,
        description='NOMAD reference to the source entry, when resolved.',
    )


class LayerProperty(ArchiveSection):
    group = Quantity(type=str, description='Property group, e.g. compositional.')
    name = Quantity(type=str)
    sub_key = Quantity(type=str, description='Optional nested key, e.g. an element.')
    determinations = SubSection(section_def=PropertyDetermination, repeats=True)


class LibraryLayer(ArchiveSection):
    id = Quantity(type=int)
    type = Quantity(type=str)
    name = Quantity(type=str)
    creation_datetime = Quantity(type=Datetime)
    position = Quantity(type=int)
    properties = SubSection(section_def=LayerProperty, repeats=True)


class LibraryComment(ArchiveSection):
    comment = Quantity(type=str)
    author = Quantity(type=str)
    datetime = Quantity(type=Datetime)


class LibraryRating(LibraryComment):
    rating = Quantity(type=int)


class LibraryReview(ArchiveSection):
    comments = SubSection(section_def=LibraryComment, repeats=True)
    ratings = SubSection(section_def=LibraryRating, repeats=True)


def property_elements(prop, logger):
    if prop.group != 'compositional':
        return []
    if prop.name == 'atomic_percent' and prop.determinations:
        return [prop.sub_key]
    if prop.name != 'elements':
        return []
    values = []
    for determination in prop.determinations:
        if determination.value is None:
            continue
        items = determination.value.get('items')
        if not isinstance(items, list):
            logger.warning(
                'Expected a list of element symbols', value=determination.value
            )
            continue
        values.extend(items)
    return values


class KameleontLibrary(CombinatorialLibrary):
    info_version = Quantity(type=str)
    identifiers = SubSection(section_def=LibraryIdentifiers)
    history = SubSection(section_def=LibraryHistory)
    layers = SubSection(section_def=LibraryLayer, repeats=True)
    review = SubSection(section_def=LibraryReview)
    event_count = Quantity(
        type=int,
        description='Number of processes, measurements and derived data events.',
    )

    def plot(self, archive, logger):
        # The inherited plot queries the search index as the main author, which
        # is unavailable when normalizing locally.
        if archive.metadata is None or archive.metadata.main_author is None:
            return
        super().plot(archive, logger)

    def normalize(self, archive, logger):
        identifiers = self.identifiers
        if identifiers is not None:
            self.name = self.name or identifiers.library_name or identifiers.library_id
            self.lab_id = self.lab_id or identifiers.library_id
            self.datetime = self.datetime or identifiers.creation_datetime
        super().normalize(archive, logger)
        history = self.history
        if history is not None:
            self.event_count = (
                len(history.processes)
                + len(history.measurements)
                + len(history.derived_data)
            )
        elements = set()
        for layer in self.layers:
            for prop in layer.properties:
                for element in property_elements(prop, logger):
                    if isinstance(element, str) and element in atomic_numbers:
                        elements.add(element)
                    else:
                        logger.warning('Invalid element symbol', element=element)

        if elements:
            if archive.results is None:
                archive.results = Results()
            if archive.results.material is None:
                archive.results.material = Material()
            existing = archive.results.material.elements
            archive.results.material.elements = sorted(set(existing or []) | elements)


class DatasetAttribute(ArchiveSection):
    name = Quantity(type=str)
    value = Quantity(
        type=JSON, description='Original attribute value in {"value": ...}.'
    )


class DatasetArray(ArchiveSection):
    m_def = Section(a_h5web=H5WebAnnotation(signal='values'))

    name = Quantity(type=str)
    long_name = Quantity(type=str)
    unit = Quantity(type=str, description='Original unit string.')
    dimensions = Quantity(type=str, shape=['*'])
    shape = Quantity(type=int, shape=['*'])
    dtype = Quantity(type=str)
    values = Quantity(
        type=HDF5Reference,
        description='Reference to the dataset in the original raw .knc file.',
    )
    attributes = SubSection(section_def=DatasetAttribute, repeats=True)


class KameleontDatasetBase(ArchiveSection):
    """Content shared by all Kameleont datasets, independent of the dataset type."""

    type = Quantity(type=MEnum('processes', 'measurements', 'derived_data'))
    library_id = Quantity(type=str)
    library = Quantity(
        type=KameleontLibrary,
        description='NOMAD reference to the dataset library entry.',
    )
    operator = Quantity(type=str)
    importing_user = Quantity(type=str)
    comments = SubSection(section_def=LibraryComment, repeats=True)
    ratings = SubSection(section_def=LibraryRating, repeats=True)
    original_data = Quantity(type=EntryData, shape=['*'])
    original_data_paths = Quantity(
        type=str,
        shape=['*'],
        description='Original database-relative paths.',
    )
    attributes = SubSection(section_def=DatasetAttribute, repeats=True)
    coordinates = SubSection(section_def=DatasetArray, repeats=True)
    data_arrays = SubSection(section_def=DatasetArray, repeats=True)

    def normalize(self, archive, logger):
        if not self.description:
            comments = [c.comment for c in self.comments if c.comment]
            if comments:
                self.description = '\n'.join(comments)
        super().normalize(archive, logger)


class KameleontProcess(KameleontDatasetBase, Process, EntryData):
    """A process listed under `processes` in the library history."""

    m_def = Section()
    type = Quantity(type=MEnum('processes'), default='processes')


class KameleontThermalEvaporation(KameleontDatasetBase, ThermalEvaporation, EntryData):
    """A thermal evaporation (PVD) process listed under `processes`."""

    m_def = Section()
    type = Quantity(type=MEnum('processes'), default='processes')


class KameleontMeasurement(KameleontDatasetBase, Measurement, EntryData):
    """A measurement listed under `measurements` in the library history."""

    m_def = Section()
    type = Quantity(type=MEnum('measurements'), default='measurements')


class KameleontAnalysis(KameleontDatasetBase, Analysis, EntryData):
    """Derived data listed under `derived_data` in the library history."""

    m_def = Section()
    type = Quantity(type=MEnum('derived_data'), default='derived_data')

    def normalize(self, archive, logger):
        if not self.inputs:
            self.inputs = [
                SectionReference(name=f'original data {index}', reference=reference)
                for index, reference in enumerate(self.original_data, start=1)
            ]
        super().normalize(archive, logger)


class KameleontDataset(KameleontDatasetBase, EntryData):
    """Deprecated: kept only so archives created before the split can be read.

    The parser no longer creates this section; reprocess the upload to migrate.
    """

    m_def = Section()
    name = Quantity(type=str)
    datetime = Quantity(type=Datetime)


DATASET_CLASSES = {
    'processes': KameleontProcess,
    'measurements': KameleontMeasurement,
    'derived_data': KameleontAnalysis,
}


m_package.__init_metainfo__()
