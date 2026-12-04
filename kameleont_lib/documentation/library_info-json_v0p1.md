# full_library_ID.`json`

This file contains information that is valid for the entire library and not only for a specific sample on it or a measurement done to it.
The top level structure of this file is a dictionary (`{ }`). Some of the keys might be mandatory, others optional.

The mandatory keys are:

| key | type | empty allowed | description | example |
| --- | ---- | ------------- | ----------- | ------- |
| `info_version` | string | False | version of the info-file | `"0.1"` |
| `library_id` | string | False | full library id (see documentation file) | `"hzb_20200602_oah_4001-08"` |
| `library_name` | string | False | short name of the library as scribed on the substrate | `"4001-8"` |
| `owner` | string | False | alias/short name of the owner | `"oah"` |
| `institute` | string | False | alias/short name of the home institute of the owner | `"hzb"` |
| `creation date` | string | False | creation date of the library, format: see example | `"2020-06-02T10:26:23.978000"` |
| `parent` | string | True, `null` | full ID of parent library, from which the current library was obtained. If not applicable set to `null`. | `"hzb_20200602_oah_4001-08"` |
| `children` | list(string) | True, `[ ]` | list of full library IDs of the libraries into which the current library was transferred (e.g. by splitting) | `["hzb_20200602_oah_4001-08", "hzb_20200602_oah_4001-09"]`
| `comments` | list(dict) | True,  `[ ]` | lists of comments that regard the entire library. Further description and example see below |  |
| `ratings` | list(dict) | True, `[ ]` | list of ratings of the quality if the library as whole. Further description and example see below |  |
| `substrate_info` | dict | True, `{ }` | dict with information about the substrate. Keys and example in the respective documentation file on the `substrate-info.json` |  |
| `processes` | list(dict) | True, `[ ]` | list of processes performed on the library. Further description and example see below |  |
| `measurements` | list(dict) | True, `[ ]` | list of measurements performed on the library. Further description and example see below |  |
| `derived_data` | list(dict) | True, `[ ]` | list of data that were derived from processes or measurements performed on the library. Further description and example see below |  |

## `comments`
TODO

## `ratings`
TODO

## `processes`, `measurements` and `derived_data`
TODO