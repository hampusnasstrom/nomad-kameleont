"""Generate the small fixture from the local Kameleont sample database."""

import argparse
import json
from pathlib import Path

import xarray as xr

LIBRARY_ID = 'hzb_20210810_eoi_4015-01'
EVENTS = {
    'processes': {'pvd_evaporation', 'annealing'},
    'measurements': {'xrf', 'uv-vis', 'pl-imaging', 'trpl'},
    'derived_data': {
        'xrf_roi_results',
        'xrf_deconvolution_results',
        'xrf_layer1_layer_results',
        'xrf_substrate_layer_results',
    },
}


def remove_missing_sources(value, selected):
    if isinstance(value, dict):
        return {
            key: remove_missing_sources(item, selected) for key, item in value.items()
        }
    if isinstance(value, list):
        return [
            remove_missing_sources(item, selected)
            for item in value
            if not (
                isinstance(item, dict)
                and isinstance(item.get('source'), str)
                and item['source'].lower().endswith('.knc')
                and item['source'].replace('\\', '/') not in selected
            )
        ]
    return value


def generate(source, destination):
    library_file = source / LIBRARY_ID / f'{LIBRARY_ID}.json'
    library = json.loads(library_file.read_text())
    selected = set()
    for category, names in EVENTS.items():
        events = library['history'][category]
        chosen = []
        for name in sorted(names):
            event = next(event for event in events if event['name'] == name)
            chosen.append(event)
            selected.add(event['path'].replace('\\', '/'))
        library['history'][category] = chosen

    library['layers'] = remove_missing_sources(library['layers'], selected)
    target_json = destination / LIBRARY_ID / f'{LIBRARY_ID}.json'
    target_json.parent.mkdir(parents=True, exist_ok=True)
    target_json.write_text(json.dumps(library, indent=2, ensure_ascii=False) + '\n')

    for path in sorted(selected):
        target = destination / path
        target.parent.mkdir(parents=True, exist_ok=True)
        with xr.open_dataset(source / path, engine='netcdf4') as dataset:
            slices = {
                dimension: slice(0, 4 if dimension in {'x', 'y'} else 32)
                for dimension in dataset.sizes
            }
            dataset.isel(slices).to_netcdf(target, engine='netcdf4')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='Root of the local sample database')
    parser.add_argument('destination', type=Path, help='Output fixture database root')
    args = parser.parse_args()
    generate(args.source, args.destination)
