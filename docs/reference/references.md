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
uploads to migrate them. The shared content lives in `KameleontDatasetBase`. It provides metadata with comments, ratings, arbitrary attributes, and source-entry references.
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
