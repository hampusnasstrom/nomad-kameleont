import json
import os
import sys
import logging
from datetime import datetime
from typing import List

import xarray as xr

from kDbCommands import DbInterface, generate_knc_path, generate_library_id
from kInfoJsonCommands import _create_library_info_dict


class Ingestor:

    def __init__(self, storage_path: str, user: str):
        self._storage_path = storage_path
        self._db_path = os.path.join(self._storage_path, 'database')
        self._ingest_path = os.path.join(self._storage_path, 'ingestion_pending')
        self._ingest_failed_path = os.path.join(self._storage_path, 'ingestion_failed')
        self._ingest_local_path = os.path.join(self._storage_path, 'locally_ingested')
        self._db_interface = DbInterface(user, self._storage_path)
        self._processed = 0
        self._logger = logging.getLogger('kIngest')
        self.setup_logger()

    def ingest(self):
        self._logger.info('Starting ingest')
        self._processed = 0
        json_files, knc_files, other_files = self.get_ingests()
        for json_file in json_files:
            self.create_library(json_file)
        for knc_file in knc_files:
            self.add_knc(knc_file)
        for other_file in other_files:
            self._logger.error('Unknown file: %s' % other_file)
            os.replace(os.path.join(self._ingest_path, other_file), os.path.join(self._ingest_failed_path, other_file))
        self._logger.info('Ingested %d files' % self._processed)

    def get_ingests(self):
        all_items = os.listdir(self._ingest_path)
        valid_items = [item for item in all_items if len(item) > 4]
        invalid_items = [item for item in all_items if len(item) < 5]
        json_files = [item for item in valid_items if item[-5:] == '.json']
        knc_files = [item for item in valid_items if item[-4:] == '.knc']
        other_files = [item for item in valid_items if item[-4:] != '.knc' and item[-5:] != '.json']
        return json_files, knc_files, other_files + invalid_items

    def create_library(self, json_file: str):
        with open(os.path.join(self._ingest_path, json_file), 'r', encoding='utf-8') as json_file_handle:
            library_info = json.load(json_file_handle)
        try:
            library_id = library_info['identifiers']['library_id']
            if self._db_interface.library_exists(library_id):
                return self.update_library(library_id, json_file)
            # Parse creation datetime
            creation_datetime = datetime.strptime(library_info['identifiers']['creation_datetime'],
                                                  '%Y-%m-%dT%H:%M:%S.%f')
            # Check that identifiers match library id
            if generate_library_id(library_info['identifiers']['institute'],
                                   creation_datetime,
                                   library_info['identifiers']['owner'],
                                   library_info['identifiers']['library_name']) != library_id:
                self._logger.error('Library identifiers do not match library id in json file: %s' % json_file)
                self._ingest_fail(json_file)
            # Create new empty info dict
            info_dict = _create_library_info_dict(library_id=library_id)
            # Populate identifiers
            info_dict['identifiers'].update({
                "library_name": library_info['identifiers']['library_name'],
                "owner": library_info['identifiers']['owner'],
                "institute": library_info['identifiers']['institute'],
                "creation_datetime": creation_datetime.strftime('%Y-%m-%dT%H:%M:%S.%f')
            })
            # Populate review
            info_dict['review'].update({
                "comments": library_info['review']['comments'],
                "ratings": library_info['review']['ratings']
            })
            # Populate layers
            info_dict['layers'] = self._insert_layers([], library_info['layers'])
            # Handle eventual parent
            library_path = os.path.join(self._db_path, library_id)
            if library_info['identifiers']['parent'] is not None:
                parent_id = library_info['identifiers']['parent']
                if self._db_interface.library_exists(parent_id):
                    with open(os.path.join(library_path, parent_id + '.json'),
                              'r+', encoding='utf-8') as json_file_handle:
                        parent_info_dict = json.load(json_file_handle)
                        parent_info_dict['identifiers']['children'].append(library_id)
                        json.dump(parent_info_dict, json_file_handle, indent=4)
                    info_dict['identifiers']['parent'] = parent_id
                else:
                    self._logger.error('Parent %s listed in json file %s does not exist' % (parent_id, json_file))
                    self._ingest_fail(json_file)
                    return
            # Make directory for the sample library
            os.mkdir(library_path)
            # Make subdirectories
            os.mkdir(os.path.join(library_path, 'processes'))
            os.mkdir(os.path.join(library_path, 'measurements'))
            os.mkdir(os.path.join(library_path, 'derived_data'))
            # Save new info dict to json and remove old file
            with open(os.path.join(library_path, library_id + '.json'), 'w') as json_file_handle:
                json.dump(info_dict, json_file_handle, indent=4)
            self._logger.info('Ingested json file: %s' % json_file)
            self._ingest_success(json_file)
            self._processed += 1
        except (KeyError, ValueError) as e:
            self._logger.error('Erroneous format of json file: %s, %s' % (json_file, str(e)))
            self._ingest_fail(json_file)

    def update_library(self, library_id: str, json_file: str):
        library_path = os.path.join(self._db_path, library_id)
        with open(os.path.join(library_path, library_id + '.json'), 'r', encoding='utf-8') as json_file_handle:
            info_dict = json.load(json_file_handle)
        with open(os.path.join(self._ingest_path, json_file), 'r', encoding='utf-8') as json_file_handle:
            update_dict = json.load(json_file_handle)
        try:
            info_dict['review']['comments'].append(update_dict['review']['comments'])
            info_dict['review']['ratings'].append(update_dict['review']['ratings'])
            for layer in update_dict['layers']:
                existing_ids = [existing['id'] for existing in info_dict['layers']]
                if layer['id'] in existing_ids:
                    index = existing_ids.index(layer['id'])
                    info_dict['layers'][index]['properties'] = self._append_properties(
                        info_dict['layers'][index]['properties'], layer['properties']
                    )
                else:
                    info_dict['layers'] = self._insert_layers(info_dict['layers'], [layer])
            with open(os.path.join(library_path, library_id + '.json'), 'w') as json_file_handle:
                json.dump(info_dict, json_file_handle, indent=4)
            self._logger.info('Ingested json update file: %s' % json_file)
            self._ingest_success(json_file)
            self._processed += 1
        except KeyError as e:
            self._logger.error('Erroneous format of json file: %s, %s' % (json_file, str(e)))
            self._ingest_fail(json_file)

    def add_knc(self, knc_file: str):
        if os.path.getsize(os.path.join(self._ingest_path, knc_file)) == 0:
            self._logger.warning('Skipping partially transferred knc file: %s' % knc_file)
            return
        try:
            with xr.open_dataset(os.path.join(self._ingest_path, knc_file)) as knc_file_handle:
                ds = knc_file_handle.load()
            library_id = ds.attrs['library_id']
            if self._db_interface.library_exists(library_id):
                library_info = self._db_interface.get_library_info(library_id)
                data_type = ds.attrs['type']
                knc_time = datetime.strptime(ds.attrs['datetime'], '%Y-%m-%dT%H:%M:%S.%f')
                knc_path = generate_knc_path(knc_dataset=ds)
                if os.path.exists(os.path.join(self._db_path, knc_path)):
                    self._logger.error('Duplicate of knc file: %s' % knc_file)
                    self._ingest_fail(knc_file)
                    return
                library_info['history'][data_type].append({"type": data_type, "name": ds.name,
                                                           "time": knc_time.strftime('%Y-%m-%dT%H:%M:%S.%f'),
                                                           "path": knc_path})
                with open(os.path.join(self._db_path, library_id, library_id + '.json'), 'w') as json_file_handle:
                    json.dump(library_info, json_file_handle, indent=4)
                ds.to_netcdf(os.path.join(self._db_path, knc_path))
                ds.close()
                self._logger.info('Ingested knc file: %s' % knc_file)
                self._ingest_success(knc_file)
                self._processed += 1
            else:
                self._logger.error('No library for knc file: %s' % knc_file)
                self._ingest_fail(knc_file)
        except (ValueError, KeyError) as e:
            self._logger.error('Erroneous format of knc file: %s, %s' % (knc_file, str(e)))
            self._ingest_fail(knc_file)

    def setup_logger(self):
        self._logger.setLevel(logging.DEBUG)
        # create file handler which logs even debug messages
        fh = logging.FileHandler(os.path.join(self._storage_path, 'kameleont.log'))
        fh.setLevel(logging.DEBUG)
        # create console handler with a higher log level
        ch = logging.StreamHandler()
        ch.setLevel(logging.ERROR)
        # create formatter and add it to the handlers
        formatter = logging.Formatter('[%(asctime)s] %(levelname)-8s %(name)-12s %(message)s',
                                      datefmt='%Y-%m-%d %H:%M:%S')
        ch.setFormatter(formatter)
        fh.setFormatter(formatter)
        # add the handlers to logger
        self._logger.addHandler(ch)
        self._logger.addHandler(fh)

    def _ingest_fail(self, file):
        os.replace(os.path.join(self._ingest_path, file), os.path.join(self._ingest_failed_path, file))

    def _ingest_success(self, file):
        if os.path.isdir(self._ingest_local_path):
            os.replace(os.path.join(self._ingest_path, file), os.path.join(self._ingest_local_path, file))
        else:
            os.remove(os.path.join(self._ingest_path, file))

    @staticmethod
    def _insert_layers(existing_layers: List[dict], layers: List[dict]) -> List[dict]:
        for layer in layers:
            existing_positions = [existing_layer["position"] for existing_layer in existing_layers]
            new_layer = {
                "id": max([existing_layer["id"] for existing_layer in existing_layers] + [-1]) + 1,
                "type": layer["type"],
                "name": layer["name"],
                "creation_datetime": datetime.strptime(layer["creation_datetime"],
                                                       '%Y-%m-%dT%H:%M:%S.%f').strftime('%Y-%m-%dT%H:%M:%S.%f'),
                "position": layer["position"],
                "properties": layer["properties"]
            }
            if layer["position"] == -1:
                new_layer["position"] = max(existing_positions + [-1]) + 1
                existing_layers.append(new_layer)
            elif layer["position"] in existing_positions:
                index = existing_positions.index(layer["position"])
                existing_layers.insert(index, new_layer)
                rest = existing_layers[index + 1:]
                for idx, val in enumerate(rest):
                    new_pos = val["position"] + 1
                    existing_layers[index + 1 + idx]["position"] = new_pos
                    if new_pos not in rest:
                        break
            else:
                existing_layers.append(new_layer)
                existing_layers = sorted(existing_layers, key=lambda item: item["position"])
        return existing_layers

    def _append_properties(self, existing_properties: dict, new_properties: dict) -> dict:
        _properties = existing_properties.copy()
        for key in new_properties:
            if isinstance(new_properties[key], list):
                for new_property in new_properties:
                    # TODO: Check property
                    pass
                _properties[key] = _properties.get(key, []) + new_properties[key]
            elif isinstance(new_properties[key], dict):
                _properties[key] = self._append_properties(_properties.get(key, {}), new_properties[key])
            else:
                raise ValueError('Invalid properties dict')
        return _properties


if __name__ == "__main__":
    if len(sys.argv) > 2:
        ingestor = Ingestor(sys.argv[2], sys.argv[1])
    else:
        ingestor = Ingestor(os.path.abspath('..'), 'Ingestor')
    ingestor.ingest()
