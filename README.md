# nomad-kameleont

A NOMAD plugin under development for ingesting data from the Kameleont
combinatorial library database.

## Status and scope

The plugin currently provides entry points for a parser, schema package and app.
The `.knc` parser is a stub: it does not yet populate an archive. The library
schema is available, but the JSON parser and dataset schema are not yet
implemented and the app is a placeholder. The plugin is not yet ready to
display Kameleont data.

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
committed test subset is planned.

To preview the documentation, install the development dependencies above and run
`mkdocs serve`.

## Installation in NOMAD

See the [installation guide](docs/how_to/install_this_plugin.md) and the
[NOMAD plugin documentation](https://nomad-lab.eu/prod/v1/staging/docs/howto/oasis/plugins_install.html).
For local NOMAD development, see
[`nomad-distro-dev`](https://github.com/FAIRmat-NFDI/nomad-distro-dev).

## Maintainer

Hampus Näsström
