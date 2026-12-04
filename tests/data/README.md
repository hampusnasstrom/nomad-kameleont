# Kameleont test data

`fixture_v0_2` is a reduced copy of the real `hzb_20210810_eoi_4015-01`
library. It includes a process, multiple measurement types and XRF-derived
data. Arrays are sliced to at most 4 points in x and y and 32 in other
dimensions; these files must not be used as scientific data. Only selected
history events are retained, and layer determinations whose source files are
not included are removed. `fixture_v1` is a synthetic version 1.0 library.

To regenerate the 0.2 fixture from the local, ignored full sample database:

```sh
python tests/data/make_fixture.py tests/data/kameleont_data tests/data/fixture_v0_2
```

The full sample database is optional and is never required in CI.
