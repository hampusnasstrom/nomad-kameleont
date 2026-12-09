# Kameleont library schema

`KameleontLibrary` models library metadata from JSON versions 0.2 and 1.0.
The JSON parser selects files with `info_version` and `identifiers.library_id`,
and rejects unsupported versions.

`KameleontLibrary` inherits from `CombinatorialLibrary` in `nomad-material-processing`.
During normalization the inherited `name`, `lab_id` and `datetime` are filled
from `identifiers.library_name`, `identifiers.library_id` and
`identifiers.creation_datetime` when not already set.

- `identifiers` stores library ID, name, owner, institute, creation time and
  parent and child IDs. The parser will map `creation_datetime` in 0.2 and
  `creation_date` in 1.0 to `creation_datetime`.
- `history` groups events by process, measurement or derived data. Each event
  keeps its original path and has a `dataset` reference for the corresponding
  NOMAD entry. The parser will map the event's `time` or `datetime` to
  `datetime`.
- `layers` contains properties with a group, name and optional nested key, such
  as the element in `compositional.atomic_percent.Pb`. Each determination
  stores its `range` or `list` kind, range bounds or discrete values, a unit,
  and its original source.
  Discrete values are stored as `{"items": [...]}` to retain both strings and
  integers in NOMAD's JSON quantity. A separate `source_reference` can hold a
  NOMAD entry reference when the source is a dataset; free text such as
  `supplier` remains in `source`.
- `review` holds comments and ratings.

Normalization adds valid element symbols from the `elements` and
`atomic_percent` properties to `results.material.elements`, preserving any
existing elements. It does not derive aggregate composition from layer ranges.
Invalid element symbols are logged. Converting source paths to references is
planned separately; these reference quantities are not populated automatically.

## Kameleont dataset schema

The parser picks the schema from the file's `type` attribute:

| `type` | Schema | Base section |
|---|---|---|
| `processes` | `KameleontProcess` | `Process` |
| `measurements` | `KameleontMeasurement` | `Measurement` |
| `derived_data` | `KameleontAnalysis` | `Analysis` |

`KameleontDataset` is deprecated and only kept so older archives load; reprocess
uploads to migrate them. Processes whose `name` starts with `pvd` and that contain source temperature
variables (`<n>_-_<material>_t`) are parsed into `KameleontThermalEvaporation`
(`ThermalEvaporation`). This is the only case where the parser reads array
values; all other arrays stay as `HDF5Reference`s.

| Kameleont variables | `ThermalEvaporation` field |
|---|---|
| `<n>_-_<material>_t` | `sources/vapor_source/temperature` (°C to K) |
| `<n>_-_<material>_pv`, `_tsp` | `sources/impinging_flux` value and set value (× 1e-6) |
| `substrate_pv`, `substrate_tsp` | `sample_parameters/substrate_temperature` (°C to K) |
| `vacuum_pressure2` | `environment/pressure` (mbar to Pa) |
| `time` | time axis, shifted to start at 0 (`process_time_in_seconds` is all zero) |

The source material comes from the variable's `long_name` (e.g. `1 - CsBr T`).
The QCM that monitors a source is found by matching `qcm*_filmnam_*` to a film
number per material (PbI2=1, CsI=2, CsBr=3, PbBr2=4, SnI2=5). Steps are split
wherever a monitored shutter (`qcm*_shtsrc_*`) switches (switches within 5 s are
merged) and are named `deposition n`, or `pre`/`post` before/after the first deposition. Sources without a matching QCM are ignored
for splitting; if none match, a single step is created. The step logic follows the reader in
`hzb-combinatorial-libraries-plugin`. The raw arrays remain in `data_arrays`. The heater output `aout` is a percentage,
not a power in watts, so it is only available there.
Shutter values below 0.5 count as closed.

The shared content lives in `KameleontDatasetBase`. It provides metadata with comments, ratings, arbitrary attributes, and source-entry references.
`original_data_paths` retains paths until references can be resolved.
Coordinates and data arrays use `DatasetArray`, which stores dimension names,
shape, data type, units and an `HDF5Reference` rather than copying the values.

Use an explicit raw-upload reference such as
`/uploads/<upload_id>/raw/<library>/<file>.knc#/intensity`. NOMAD's H5Web
client otherwise treats the `.knc` extension as an archive reference. Array
sections expose an H5Web signal, but automatic x/y heatmaps and line plots have
not yet been verified for Kameleont's raw netCDF layout. 

During normalization the comments are joined into the inherited `description`
when it is empty, and `KameleontAnalysis` turns `original_data` into the
`inputs` of the analysis. The `library` reference is not mapped to `samples`,
because `CombinatorialLibrary` is not a base-sections v2 `System`.
