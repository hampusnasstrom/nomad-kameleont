# full_library_ID.`json`

This file contains information that is valid for the entire library and not only for a specific sample on it or a measurement done to it.
It consists of a deeply nested dict, with the following structure as a minimum:
```
{
    "info_version": "1.0",
    "identifiers": {
        "library_id": "",
        "library_name": "",
        "owner": "",
        "institute": "",
        "creation_datetime": "",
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
``` 

## `info_version`
Version of the info file. This very file is about the version `1.0`

## `identifiers`
Information that serves to identify the library rather than describing properties of it.

| key | type | description | example |
| --- | ---- | ----------- | ------- |
| `library_id` | string |  full library id (see documentation file) | `"hzb_20200602_oah_4001-08"` |
| `library_name` | string |  short name of the library as scribed on the substrate | `"4001-8"` |
| `owner` | string |  alias/short name of the owner | `"oah"` |
| `institute` | string |  alias/short name of the home institute of the owner | `"hzb"` |
| `creation_date` | string |  creation date of the library, format: see example | `"2020-06-02T10:26:23.978000"` |
| `parent` | string | full ID of parent library, from which the current library was obtained. If not applicable set to `null`. | `"hzb_20200602_oah_4001-08"` or `null` |
| `children` | list(string) | list of full library IDs of the libraries into which the current library was transferred (e.g. by splitting) | `["hzb_20200602_oah_4001-08", "hzb_20200602_oah_4001-09"]` or `[]`

## `history`
The history of the library described events that happened to the library, where one `*.knc`-file exists for each event.
These events are split up into the three categories `processes`, `measurements` and `derived data`.

* `processes` are events that generally change the library.
Examples range cleaning of the substrate over the deposition of a layer, an annealing step to etching off of specific layers.

* `measurements` are events that generally do not change the library but gain information about the properties of a library.
The information gained can concern the entire library (e.g. weight by scaling) or specific samples of the library (e.g. composition by XRF).

* `derived_data` is information that is gained from already existing data i.e. from `processes`, `measurements`  and/or other `derived_data`.
Examples for these are smoothing of data, background subtraction, calculations (e.g. transmittance from raw spectra, bandgap from the absorption coefficient) or simulations

The values for the entries of these three categories are lists, which in turn contain one dict per event.
These event dicts feature the same structure for all three categories, which is:

| key | type | description | example |
| --- | ---- | ----------- | ------- |
| `type` | `str` | type of event; redundant but helpful for sorting | `"processes"`, `"measurements"` or `"derived_data"`
| `name` | `str` | full name of the event as found in the corresponding `*.knc`-file | `"uv-vis_reflection"`
| `datetime` | `str` | finishing time of `processes` or `measurements`, or starting time of calculation for `derived_data` | `"2020-06-15T10:00:36.495000"`
| `path` | `str` | link to the `*.knc`-file relative to the root of the kameleont database | `"hzb_20200602_oah_4001-08\\measurements \\hzb_20200602_oah_4001-08_uv-vis_reflection_2020-06-15T10h00m.knc"`

## `layers`
List of layers contained in the library, which in turn are a (deeply nested) dicts describing the layer and its properties.
The list does not necessarily contain all layers present in the library.

The structure of each entry in the `layers`-list is as follows:

| key | type | description | example |
| --- | ---- | ----------- | ------- |
| `id` | `int` | unique identifier of the layer (counting in the order of adding) | `1`
| `type` | `str` | type of the layer | allowed values are `"substrate"`, `"buffer"`, `"contact"`, `"absorber"` (probably others, check code)
| `name` | `str` | human readable name of the layer | `"Fused Quartz glass by Weidner"`
| `creation_datetime` | `str` | creation datetime for the layer (for substrates ideally the manufacturing) | `"2020-06-15T10:00:36.495000"`
| `position` | `int` | position of the layer within the stack counting from substrate = 0; not necessarily gapless | `0`
| `properties` | `Dict` | dictionary with the properties of the layer | see below

### `properties` dict
For easier understanding try following the example below. 
* This dict in turn contains (nested) dicts, sorting the properties by type (e.g. `physical`).
    * The value of each entry in the type-dict is a dict itself, where each dict stands for one property (e.g. `x_length`).
        * Each property contains a list of dicts (one property can be determined multiple times (and by different techniques), thus the list.).
        Each dict contains the information of one determination of the property.
            * Each determination can be either of the type `range` or `list`. (Likely all determinations of one property should be the same type) 

##### `range`:
A `range` property is for numeric information, stating that the value of a quantity is in the given range for all samples in the library.
A `range` property dict has the following entries:

| key | type | description | example |
| --- | ---- | ----------- | ------- |
| `value_high` | `float` | upper boundary of range | `49.9`
| `value_low` | `float` | lower boundary of range | `50.1`
| `unit` | `str` | unit of the quantity | `"mm"`
| `source` | `str` | source of the information (i.e. link to the `*.knc`-file relative to the root of the kameleont database) | `"hzb_20200602_oah_4001-08\\measurements \\hzb_20200602_oah_4001-08_uv-vis_reflection_2020-06-15T10h00m.knc"`
*Remark*: `value_high` and `value_low` may be identical. 
 
##### `list`:
A `list` property is for information in which the value of a quantity can be given as by (a few) discrete items e.g. the chemical elements contained in a layer.
A `range` property dict has the following entries:

| key | type | description | example |
| --- | ---- | ----------- | ------- |
| `value` | `List[Union[str, int]]` | list of discrete values for the quantity | `["Si", "O"]`
| `unit` | `str` | unit of the quantity | `""`
| `source` | `str` | source of the information (i.e. link to the `*.knc`-file relative to the root of the kameleont database) | `"hzb_20200602_oah_4001-08\\measurements \\hzb_20200602_oah_4001-08_uv-vis_reflection_2020-06-15T10h00m.knc"`

A non conclusive (check the code for full list of options) example of this structure is:
``` 
"layers": [
    {
        "id": 0,
        "type": "substrate",
        "name": "Fused Quartz glass by Weidner",
        "creation_datetime": "2020-06-02T18:34:38.192000",
        "position": 0,
        "properties": {
            "physical": {
                "x_length": [ 
                    {
                        "value_high": 49.5,
                        "value_low": 50.5,
                        "unit": "mm",
                        "source": "supplier"
                    }
                ],
                "y_length": [ {} ],
                "thickness": [ {} ]
            },
            "compositional": {
                "elements": [ 
                    {
                        "value": ["Si", "O"],
                        "unit": "",
                        "source": "supplier"
                    
                ],
                "formula": [ {} ]
            },
            "structural": {
                "space_group": [ {} ]
            },
            "optoelectronic": {
                "bandgap": [ {} ]
            }
        }
    } 
]
```

## `review`
Dict that contains entries for `comments` and `ratings` of the library, which in turn have lists od the given type as values.

### `comments`
`comments` are remarks about the library that cannot be seen from the data.
Each `comment` is in turn a dict with the following entries:

| key | type | description | example |
| --- | ---- | ----------- | ------- |
|`comment` | `str` | actual comment as text | `"library was scratched by UV-Vis setup"` |
|`author` | `str` | alias of the user who placed the comment | `"oah"` |
|`datetime` | `str` | datetime, when the comment was placed | `"2020-06-02T18:34:38.192000"`|

### `rating`
`rating` are remarks about the quality of the library.
Each `rating` is in turn a dict with the following entries:

| key | type | description | example |
| --- | ---- | ----------- | ------- |
|`rating` | `int` | rating of the library between 1 (horrible) and 5 (perfect) | `2` |
|`comment` | `str` | reason for the rating | `"Evaporation rates oscillating heavily during deposition"` |
|`author` | `str` | alias of the user who placed the rating | `"oah"` |
|`datetime` | `str` | datetime, when the comment was rating | `"2020-06-02T18:34:38.192000"`|