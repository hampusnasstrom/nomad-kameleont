from datetime import datetime
from typing import Union, Tuple, List, Dict, Any

info_version = '0.2'  # Current version of info.json structure


def _create_library_info_dict(library_id: str) -> dict:
    """
    Create empty library info dict with library_id. Used for creating new library and update jsons.

    :param library_id: The library id for the empty dict
    :type library_id: str
    :return: Empty library info dict
    :rtype: dict
    """
    return {
        "info_version": info_version,
        "identifiers": {
            "library_id": library_id,
            "library_name": None,
            "owner": None,
            "institute": None,
            "creation_datetime": None,
            "parent": None,
            "children": []
        },
        "history": {
            "processes": [],
            "measurements": [],
            "derived_data": []
        },
        "layers": [],
        "review": {
            "comments": [],
            "ratings": []
        }
    }


class LibraryComment:

    def __init__(self, library_id: str, comment: str, author: str):
        self.library_id = library_id
        self.comment = {
            "comment": comment,
            "author": author,
            "datetime": datetime.now().strftime('%Y-%m-%dT%H:%M:%S.%f')
        }


class LibraryRating:

    def __init__(self, library_id: str, rating: int, comment: str, author: str):
        self.library_id = library_id
        if 0 < rating < 6:
            self.rating = {
                "rating": rating,
                "comment": comment,
                "author": author,
                "datetime": datetime.now().strftime('%Y-%m-%dT%H:%M:%S.%f')
            }
        else:
            raise ValueError("Rating %d not value from 1 to 5")


class LibraryLayer:

    def __init__(self, library_id: str, layer_type: str, name: str, creation_datetime: datetime, position: int = -1):
        self.library_id = library_id
        self.layer = {
            "id": -1,
            "type": layer_type,
            "name": name,
            "creation_datetime": creation_datetime.strftime('%Y-%m-%dT%H:%M:%S.%f'),
            "position": position,
            "properties": {}
        }

    def add_property(self, keys: List[str],
                     value: Union[Tuple[float, float], List[Union[str, int]]], unit: str, source: str):
        if isinstance(value, tuple):
            layer_property = {
                "value_low": min(value),
                "value_high": max(value),
                "unit": unit,
                "source": source
            }
        elif isinstance(value, list):
            layer_property = {
                "value": value,
                "unit": unit,
                "source": source
            }
        else:
            raise TypeError("Attribute 'value' not of type tuple or list")
        self.layer["properties"] = append_nested_list_item(nested_dict=self.layer["properties"], keys=keys,
                                                           value=layer_property)


class LibraryLayerProperty:

    def __init__(self, library_id: str, layer_id: int, keys: List[str],
                 value: Union[Tuple[float, float], List[Union[str, int]]], unit: str, source: str):
        self.library_id = library_id
        self.layer_id = layer_id
        self.keys = keys
        if isinstance(value, tuple):
            self.layer_property = {
                "value_low": min(value),
                "value_high": max(value),
                "unit": unit,
                "source": source
            }
        elif isinstance(value, list):
            self.layer_property = {
                "value": value,
                "unit": unit,
                "source": source
            }
        else:
            raise TypeError("Attribute 'value' not of type tuple or list")


def get_valid_layer_properties():
    # TODO: implement that this is read from a resource file of the database
    return {
        "physical": {
          "x_length": "range",
          "y_length": "range",
          "thickness": "range"
        },
        "compositional": {
          "elements": "list",
          "formula": "list",
          "atomic_percent": {
              "any_element": "range"
          },
          "weight_percent": {
              "any_element": "range"
          }
        },
        "structural": {
          "space_group": "list"
        },
        "optoelectronic": {
          "bandgap": "range",
          "pl_max": "range"
        }
    }


def create_update_json(update_items: List[Union[LibraryComment, LibraryRating, LibraryLayer,
                                                LibraryLayerProperty]]) -> List[Dict]:
    """ Method to create a list of json dicts, that is meant to update a library_info json file.

    The update_items list may contain a combination of content of the various type even  for different libraries. The
    return dicts fulfill the minimum requirements for a library_info json. The only additional information in it
    are the entries that are to be added to the existing full library info json.

    :param update_items: A list that may contain a combination of instances of the given types, that should be added
    to the update json
    :type update_items: List[Union[LibraryComment, LibraryRating, LibraryLayer, LibraryLayerProperty]]
    :return: List of dicts, that can be saved as json files for updating the library_info json
    :rtype: List[Dict]
    """
    update_dicts = []
    library_ids = []
    for update_item in update_items:
        if update_item.library_id not in library_ids:
            library_ids.append(update_item.library_id)
            update_dicts.append(_create_library_info_dict(update_item.library_id))
        library_index = library_ids.index(update_item.library_id)
        update_dicts[library_index] = insert_into_json(json_dict=update_dicts[library_index], update_item=update_item)

    return update_dicts


def insert_into_json(json_dict: Dict,
                     update_item: Union[LibraryComment, LibraryRating, LibraryLayer, LibraryLayerProperty]) -> Dict:
    if isinstance(update_item, LibraryComment):
        json_dict['review']['comments'].append(update_item.comment)
    elif isinstance(update_item, LibraryRating):
        json_dict['review']['ratings'].append(update_item.rating)
    elif isinstance(update_item, LibraryLayer):
        json_dict['layers'].append(update_item.layer)
    elif isinstance(update_item, LibraryLayerProperty):
        existing_layer_ids = [layer['id'] for layer in json_dict['layers']]
        if update_item.layer_id not in existing_layer_ids:
            json_dict['layers'].append({"id": update_item.layer_id, "properties": {}})
            idx = -1
        else:
            idx = existing_layer_ids.index(update_item.layer_id)
        properties_dict = json_dict['layers'][idx].get('properties', {})
        json_dict['layers'][idx]['properties'] = append_nested_list_item(nested_dict=properties_dict,
                                                                         keys=update_item.keys,
                                                                         value=update_item.layer_property)

    return json_dict


def get_nested(nested_dict: dict, keys: List[str], default: Any = None) -> Any:
    """
    Help function for getting value from nested dict
    Inspired by comment from Alex on https://www.haykranen.nl/2016/02/13/handling-complex-nested-dicts-in-python/

    :param nested_dict: The nested dict from where to get the value
    :type nested_dict: dict
    :param keys: List of keys to reach the value from the top down
    :type keys: List[str]
    :param default: Default value if subset of keys is not defined, if None any undefined key will raise KeyError.
    :type default: Any
    :return: The value for the last key
    :rtype: Any
    """
    if not isinstance(keys, list):
        raise TypeError('expected type list for keys argument, got type %s' % type(keys))
    elif not isinstance(nested_dict, dict):
        raise TypeError('expected type dict for nested_dict argument, got type %s' % type(nested_dict))
    elif len(keys) == 0:
        raise AttributeError('keys list is empty')
    else:
        _keys = keys.copy()
        key = _keys.pop(0)
        if key not in nested_dict:
            if default is None:
                raise KeyError(key)
            else:
                return default
        if len(_keys) == 0:
            return nested_dict[key]
        else:
            return get_nested(nested_dict[key], _keys, default)


def set_nested(nested_dict: dict, keys: List[str], value: Any) -> dict:
    """
    Help function for setting value in nested dict
    Inspired by comment from Alex on https://www.haykranen.nl/2016/02/13/handling-complex-nested-dicts-in-python/

    :param nested_dict: The nested dict for which to set the value
    :type nested_dict: dict
    :param keys: List of keys to reach the value from the top down
    :type keys: List[str]
    :param value: Value to set
    :type value: Any
    :return: The dict populated with the new value.
    :rtype: dict
    """
    if not isinstance(keys, list):
        raise TypeError('expected type list for keys argument, got type %s' % type(keys))
    elif not isinstance(nested_dict, dict):
        raise TypeError('expected type dict for nested_dict argument, got type %s' % type(nested_dict))
    elif len(keys) == 0:
        raise AttributeError('keys list is empty')
    else:
        _nested_dict = nested_dict.copy()
        _keys = keys.copy()
        key = _keys.pop(0)
        if len(_keys) == 0:
            _nested_dict[key] = value
            return _nested_dict
        else:
            _nested_dict[key] = set_nested(_nested_dict.get(key, {}), _keys, value)
            return _nested_dict


def append_nested_list_item(nested_dict: dict, keys: List[str], value: Any) -> dict:
    nested_list = get_nested(nested_dict=nested_dict, keys=keys, default=[])
    nested_list.append(value)
    return set_nested(nested_dict=nested_dict, keys=keys, value=nested_list)


if __name__ == "__main__":
    test_new_layer = LibraryLayer("some_id", "substrate", "Fused silica glass", datetime.now(), position=0)
    test_property = LibraryLayerProperty("some_id", 1, ['compositional', 'elements'], ['Pb', 'Cs'], unit="",
                                         source='test')
    test_property_2 = LibraryLayerProperty("some_id", 1, ['structural', 'space_group'], ['Pbnm'], unit="",
                                           source='test')
    test_new_layer_2 = LibraryLayer("some_other_id", "substrate", "Fused silica glass", datetime.now(), position=0)
    test_property_3 = LibraryLayerProperty("some_other_id", 1, ['physical', 'thickness'], (490, 510), unit="nm",
                                           source='test')
    import json

    print(json.dumps(create_update_json([test_new_layer, test_property, test_property_2, test_property_3,
                                         test_new_layer_2]), indent=4))
