# nomad-kameleont

A NOMAD plugin under development for ingesting data from the Kameleont
combinatorial library database.

## Status and scope

The plugin currently provides entry points for a parser, schema package and app.
The library JSON parser and schema support versions 0.2 and 1.0. The `.knc`
parser records dataset metadata and HDF5 references to arrays in the original
raw file, without loading or copying array values. It requires upload metadata
and HDF5-backed netCDF files; invalid or incomplete files fail processing.
Library history, dataset sources and dataset-to-library links use same-upload
archive references; the original paths remain available. References are derived
from mainfile paths rather than requiring the target to be processed first. A
missing target remains unresolved until it is uploaded and processed. Upload
the database root containing library folders (or keep that layout in a
subfolder of the upload).

The Kameleont app (`/explore/kameleont`) searches library and dataset entries
together. The menu filters by entry type, institute, owner, library ID, name,
creation date, elements (periodic table), layer type, event type, event name,
operator and the events present in a library's history. The results table
shows library ID, name, owner, creation date and event count by default, and
the dashboard shows an element periodic table and histograms of institutes,
owners, event types, event names, creation dates, events per library and layer
types. Array visualization is not yet implemented.

The intended implementation will support library JSON versions 0.2 and 1.0,
and `.knc` datasets containing processes, measurements and derived data.
Array values are intended to remain in the raw files and be accessed through
NOMAD HDF5 references. The format documentation and legacy tools are in
[`kameleont_lib/`](kameleont_lib/); they are reference material, not the plugin
implementation.

## Development

Clone the repository and install the plugin and development dependencies
in a virtual environment:

```sh
git clone https://github.com/hampusnasstrom/nomad-kameleont.git
cd nomad-kameleont
python3 -m venv .venv
. .venv/bin/activate
pip install -e '.[dev]'
```

Run the tests and the CI lint check:

```sh
python -m pytest -sv tests
ruff check .
```

Ruff excludes the legacy `kameleont_lib` reference tools from linting; plugin
code and tests remain checked. The full local sample data under
`tests/data/kameleont_data/` is large and ignored by Git. A representative
subset is committed under `tests/data/fixture_v0_2/`.

To preview the documentation, install the development dependencies above and run
`mkdocs serve`.

## Installation in NOMAD

See the [installation guide](docs/how_to/install_this_plugin.md) and the
[NOMAD plugin documentation](https://nomad-lab.eu/prod/v1/staging/docs/howto/oasis/plugins_install.html).
For local NOMAD development, see
[`nomad-distro-dev`](https://github.com/FAIRmat-NFDI/nomad-distro-dev).

## Maintainer

Hampus Näsström
