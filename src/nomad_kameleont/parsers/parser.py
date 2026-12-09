import json

import h5py
import numpy as np
from nomad.parsing.parser import MatchingParser
from xarray.backends import NetCDF4DataStore

from nomad_kameleont.parsers.pvd import (
    build_steps,
    is_pvd,
    read_arrays,
    source_materials,
)
from nomad_kameleont.parsers.references import database_root, entry_reference
from nomad_kameleont.schema_packages.schema_package import (
    DATASET_CLASSES,
    DatasetArray,
    DatasetAttribute,
    KameleontThermalEvaporation,
    LibraryComment,
    LibraryRating,
)


def _json_value(value):
    if isinstance(value, np.ndarray):
        return _json_value(value.tolist())
    if isinstance(value, np.generic):
        return _json_value(value.item())
    if isinstance(value, bytes):
        return value.decode('utf-8')
    if isinstance(value, (list, tuple)):
        return [_json_value(item) for item in value]
    return value


def _attributes(attributes):
    return [
        DatasetAttribute(name=name, value={'value': _json_value(value)})
        for name, value in attributes.items()
    ]


def _review(value, section):
    if isinstance(value, str):
        value = json.loads(value)
    if isinstance(value, np.ndarray):
        value = value.tolist()
    if not isinstance(value, list):
        raise ValueError(f'Expected a list for {section.__name__}')
    return [section(**item) for item in value]


def _array(name, variable, reference):
    return DatasetArray(
        name=name,
        long_name=variable.attrs.get('long_name'),
        unit=variable.attrs.get('units'),
        dimensions=list(variable.dims),
        shape=list(variable.shape),
        dtype=str(variable.dtype),
        values=f'{reference}#/{name}',
        attributes=_attributes(variable.attrs),
    )


class KameleontParser(MatchingParser):
    def parse(self, mainfile, archive, logger, child_archives=None):
        if (
            not archive.metadata
            or not archive.metadata.upload_id
            or not archive.metadata.mainfile
        ):
            raise ValueError(
                'Kameleont parser requires upload_id and mainfile metadata'
            )
        if not h5py.is_hdf5(mainfile):
            raise ValueError(f'Kameleont dataset is not a valid HDF5 file: {mainfile}')
        reference = (
            f'/uploads/{archive.metadata.upload_id}/raw/{archive.metadata.mainfile}'
        )
        # Use xarray's datastore directly: open_dataset eagerly indexes coordinates
        # in xarray versions that support Python 3.10.
        with NetCDF4DataStore.open(mainfile, mode='r') as store:
            attrs = store.get_attrs()
            variables = store.get_variables()
            coordinates = {
                name for name, variable in variables.items() if variable.dims == (name,)
            }
            for variable in variables.values():
                coordinates.update(variable.attrs.get('coordinates', '').split())
            coordinates.update(attrs.get('coordinates', '').split())
            arrays = {
                name: _array(name, variable, reference)
                for name, variable in variables.items()
            }
            original_data = attrs.get('original_data', '')
            if isinstance(original_data, str):
                original_data = [
                    path.strip() for path in original_data.split(',') if path.strip()
                ]
            else:
                original_data = _json_value(original_data)
            root = database_root(archive, 3, logger)
            original_references = [
                reference
                for path in original_data
                if (reference := entry_reference(archive, root, path, logger))
            ]
            library_id = attrs.get('library_id')
            library_reference = (
                entry_reference(
                    archive, root, f'{library_id}/{library_id}.json', logger
                )
                if library_id
                else None
            )
            dataset_type = attrs.get('type')
            if dataset_type not in DATASET_CLASSES:
                raise ValueError(
                    f'Unsupported Kameleont dataset type: {dataset_type!r}'
                )
            dataset_class = DATASET_CLASSES[dataset_type]
            extra = {}
            materials = (
                source_materials(variables)
                if dataset_type == 'processes' and is_pvd(attrs.get('name'))
                else {}
            )
            if materials:
                dataset_class = KameleontThermalEvaporation
                extra['steps'] = build_steps(
                    read_arrays(variables, materials), materials, logger
                )
            archive.data = dataset_class(
                **extra,
                **{
                    name: attrs[name]
                    for name in (
                        'type',
                        'library_id',
                        'name',
                        'datetime',
                        'operator',
                        'importing_user',
                    )
                    if name in attrs
                },
                comments=_review(attrs.get('comments', []), LibraryComment),
                ratings=_review(attrs.get('ratings', []), LibraryRating),
                original_data_paths=original_data,
                original_data=original_references,
                library=library_reference,
                attributes=_attributes(attrs),
                coordinates=[
                    array for name, array in arrays.items() if name in coordinates
                ],
                data_arrays=[
                    array for name, array in arrays.items() if name not in coordinates
                ],
            )
