# Install the plugin

For development, clone the repository, create a Python virtual environment and
install the plugin with its development dependencies:

```sh
git clone https://github.com/hampusnasstrom/nomad-kameleont.git
cd nomad-kameleont
python3 -m venv .venv
. .venv/bin/activate
pip install -e '.[dev]'
```

For a NOMAD Oasis, consult the
[NOMAD plugin installation guide](https://nomad-lab.eu/prod/v1/staging/docs/howto/oasis/plugins_install.html).
The plugin is currently scaffolding only; installation does not yet enable
ingestion of Kameleont data.
