import re

import numpy as np
from nomad.datamodel.metainfo.basesections import (
    PubChemPureSubstanceSection,
    PureSubstanceComponent,
)
from nomad_material_processing.vapor_deposition.general import (
    ChamberEnvironment,
    Pressure,
    Temperature,
)
from nomad_material_processing.vapor_deposition.pvd.general import (
    ImpingingFlux,
    PVDSampleParameters,
    SourcePower,
)
from nomad_material_processing.vapor_deposition.pvd.thermal import (
    ThermalEvaporationHeater,
    ThermalEvaporationHeaterTemperature,
    ThermalEvaporationSource,
    ThermalEvaporationStep,
)

# Film number configured on the QCM (`qcm*_filmnam_*`) for each source material.
FILM_NUMBERS = {'PbI2': 1, 'CsI': 2, 'CsBr': 3, 'PbBr2': 4, 'SnI2': 5}
QCMS = ('qcm1_1', 'qcm1_2', 'qcm2_1', 'qcm2_2')
# Substrate to source distance in the Kameleont chamber, in metres.
DISTANCE_TO_SOURCE = float(np.linalg.norm([41.54e-3, 26.06e-3, 201.12e-3]))
SOURCE_TEMPERATURE = re.compile(r'^(\d+)_-_(.+)_t$')
LONG_NAME = re.compile(r'^(\d+) - (\S+) T$')
MERGE_WINDOW = 5  # seconds


def is_pvd(name):
    return isinstance(name, str) and name.lower().startswith('pvd')


def source_materials(variables):
    """Maps the source number to the material, e.g. {1: 'CsBr'}."""
    materials = {}
    for key, variable in variables.items():
        if not SOURCE_TEMPERATURE.match(key):
            continue
        # The long name looks like '1 - CsBr T'.
        match = LONG_NAME.match(str(variable.attrs.get('long_name', '')))
        if match:
            materials[int(match.group(1))] = match.group(2)
    return dict(sorted(materials.items()))


def _key(number, material, suffix):
    return f'{number}_-_{material.lower()}_{suffix}'


def _mode_nonzero(values):
    unique, counts = np.unique(values, return_counts=True)
    return bool(np.any(unique[counts == counts.max()] != 0))


def _shutters(data, materials, logger):
    """Shutter variable of the QCM monitoring each source, if it can be resolved."""
    qcm_by_film = {int(data[f'{qcm[:-2]}_filmnam_{qcm[-1]}'][0]): qcm for qcm in QCMS}
    shutters = []
    for material in materials.values():
        qcm = qcm_by_film.get(FILM_NUMBERS.get(material))
        if qcm is None:
            logger.warning('No QCM found for source material', material=material)
            return []
        shutters.append(f'{qcm[:-2]}_shtsrc_{qcm[-1]}')
    return shutters


def step_boundaries(time, data, shutters):
    boundaries = []
    for shutter in shutters:
        values = data[shutter]
        switches = np.flatnonzero(np.r_[True, np.diff(values) != 0])
        for switch_time in time[switches]:
            if not any(abs(t - switch_time) < MERGE_WINDOW for t in boundaries):
                boundaries.append(switch_time)
    if not boundaries:
        boundaries.append(time[0])
    boundaries = sorted(boundaries)
    boundaries.append(time[-1])
    return boundaries


def _source(data, number, material, rows, time):
    return ThermalEvaporationSource(
        name=material,
        material=[
            PureSubstanceComponent(
                pure_substance=PubChemPureSubstanceSection(molecular_formula=material)
            )
        ],
        impinging_flux=[
            ImpingingFlux(
                value=1e-6 * data[_key(number, material, 'pv')][rows],
                set_value=1e-6 * data[_key(number, material, 'tsp')][rows],
                time=time[rows],
                set_time=time[rows],
                measurement_type='Quartz Crystal Microbalance',
            )
        ],
        vapor_source=ThermalEvaporationHeater(
            temperature=ThermalEvaporationHeaterTemperature(
                value=data[_key(number, material, 't')][rows] + 273.15,
                time=time[rows],
            ),
            power=SourcePower(
                value=data[_key(number, material, 'aout')][rows], time=time[rows]
            ),
        ),
    )


def build_steps(data, materials, logger):
    """
    Builds the `ThermalEvaporationStep`s from the arrays of a PVD `.knc` file.

    `data` maps variable names to 1D arrays. Steps are split where the shutter of
    any source switches. The time axis is the file's `time` coordinate shifted to
    start at zero, since `process_time_in_seconds` is zero in these files.
    """
    time = np.asarray(data['time'], dtype=float)
    time = time - time[0]
    shutters = _shutters(data, materials, logger)
    boundaries = step_boundaries(time, data, shutters)
    steps = []
    deposition = 0
    for index, start in enumerate(boundaries[:-1]):
        end = boundaries[index + 1]
        last = index == len(boundaries) - 2
        rows = (time >= start) & ((time <= end) if last else (time < end))
        if not rows.any():
            continue
        depositing = any(_mode_nonzero(data[s][rows]) for s in shutters)
        if depositing:
            deposition += 1
            name = f'deposition {deposition}'
        else:
            name = 'pre' if not steps else 'post'
        steps.append(
            ThermalEvaporationStep(
                name=name,
                creates_new_thin_film=depositing,
                duration=end - start,
                sources=[
                    _source(data, number, material, rows, time)
                    for number, material in materials.items()
                ],
                sample_parameters=[
                    PVDSampleParameters(
                        substrate_temperature=Temperature(
                            value=data['substrate_pv'][rows] + 273.15,
                            set_value=data['substrate_tsp'][rows] + 273.15,
                            time=time[rows],
                            set_time=time[rows],
                            measurement_type='Heater thermocouple',
                        ),
                        heater='Resistive element',
                        distance_to_source=[DISTANCE_TO_SOURCE] * len(materials),
                    )
                ],
                environment=ChamberEnvironment(
                    pressure=Pressure(
                        value=data['vacuum_pressure2'][rows] * 1e2,  # mbar to Pa
                        time=time[rows],
                    )
                ),
            )
        )
    return steps


def read_arrays(variables, materials):
    """Reads only the variables needed by `build_steps`."""
    names = {'time', 'substrate_pv', 'substrate_tsp', 'vacuum_pressure2'}
    for number, material in materials.items():
        names.update(_key(number, material, s) for s in ('pv', 'tsp', 't', 'aout'))
    for qcm in QCMS:
        names.add(f'{qcm[:-2]}_filmnam_{qcm[-1]}')
        names.add(f'{qcm[:-2]}_shtsrc_{qcm[-1]}')
    return {
        name: np.asarray(variables[name].values).ravel()
        for name in names
        if name in variables
    }
