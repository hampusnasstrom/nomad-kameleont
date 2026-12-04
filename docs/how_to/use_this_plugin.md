# Use the plugin

The Kameleont parser currently matches `.knc` files but does not parse their
contents. The library JSON parser supports versions 0.2 and 1.0; dataset
parsing and the app are not yet implemented. Library history and property
source paths are retained as strings but are not yet resolved to NOMAD
references. Do not rely on the current plugin to display Kameleont data.

The intended input consists of library JSON files and `.knc` datasets. The
repository's `kameleont_lib/documentation` directory describes their formats.
Usage instructions will be added when the parsers, schemas and app are ready.
