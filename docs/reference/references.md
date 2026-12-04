# Kameleont library schema

`KameleontLibrary` models library metadata from JSON versions 0.2 and 1.0.
The JSON parser selects files with `info_version` and `identifiers.library_id`,
and rejects unsupported versions.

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
