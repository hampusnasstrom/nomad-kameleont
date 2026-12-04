# Dataset Structure
Each process, measurement and set of derived data is stored in an xarray `Dataset` object. See 
[xarray.pydata.org](http://xarray.pydata.org) for more details. The `Dataset` will contain zero or more `DataArray`s 
with the same *dimensions* and identical *dimension coordinates*, i.e. the same values. All `DataArray`s must be named 
with a lower case name without spaces.

### Dimensions
All `DataArray`s, and therefore `Dataset`s, **must** have `'x'` as the first *dimension* 
and `'y'` as the second *dimension* with optional additional *dimensions* place after. 

See [xarray.pydata.org](http://xarray.pydata.org/en/stable/terminology.html#term-Dimension)
for details on *dimensions*.

### Coordinates
All *coordinates* must be named and contain the attributes:
* `'unit'`: `str`, unit of the data, can be formatted with LaTeX e.g. `r"$\mu\mathrm{m}^{3}$"`. Use empty string `""` 
for unitless data. 
* `'long_name'`: `str`, name of coordinate e.g. `"Photon Energy"`

*Coordinates* are their own *coordinates* which is achieved by passing the name and values as *coordinates*:
```
values = np.array([1,2,3])
coordinate = DataArray(
    data=values,
    coords=[("photon_energy", values)],
    name="photon_energy",
    attrs={
        'units': "eV",
        'long_name': "Photon Energy"
    }
)
```

See [xarray.pydata.org](http://xarray.pydata.org/en/stable/terminology.html#term-Coordinate)
for details on *coordinates*.

### Dataset Attributes
#### General 
##### Required
* `'type'`: `str`, with possible values `'measurements'`,`'processes'` or `'derived_data'`
* `'library_id'`: `str`, full library id (see documentation file)
* `'name'`: `str`, lower case without spaces (file name safe)
* `'datetime'`: `str`, date and time of data creation in format `'%Y-%m-%dT%H:%M:%S.%f'`. Measurement start for 
measurements, process start for processes and saving time for derived data.
* `'operator'`: `str`, alias of operator
* `'importing_user'`: `str`, alias for user creating the `Dataset`
* `'comments'`: `str` from `json.dumps(List[dict])`, comments are dictionaries with *keys*:
    * `'comment'`: `str`, text of the comment
    * `'author'`: `str`, alias of author
    * `'datetime'`: `str`, date and time of the comment in format `'%Y-%m-%dT%H:%M:%S.%f'`
* `'ratings'`: `str` from `json.dumps(List[dict])`, ratings are dictionaries with *keys*:
    * `'rating'`: `int`, rating from 1 to 5
    * `'comment'`: `str`, comment to rating
    * `'author'`: `str`, alias of author
    * `'datetime'`: `str`, date and time of the rating in format `'%Y-%m-%dT%H:%M:%S.%f'`

These are used to generate the file path for the `Dataset`
```
file_path = os.path.join(dataset['type'],
                         %s_%s_%s' % (
                            datset['library_id'],
                            dataset['name'],
                            datetime.strptime(dataset['datetime'],'%Y-%m-%dT%H:%M:%S.%f').strftime(
                                '%Y-%m-%dT%Hh%Mm'
                            )
                         )
)
```
##### Optional
Any attributes which apply for the whole `Dataset` i.e. is valid for every `DataArray` within.

#### Processes 
##### Required

#### Measurements 
##### Required

#### Derived Data 
##### Required
* `'original_data'`: `[str]`, list of paths (relative to database root) to the measurements, processes or derived data 
that the derived data is based on. E.g. calculation of absorption coefficient could use thickness from process and two 
measurements; transmittance and reflectance:
```
['hzb_20200602_oah_4001-08\processes\hzb_20200602_oah_4001-08_PVD_2020-06-03T11h21m.knc',
 'hzb_20200602_oah_4001-08\measurements\hzb_20200602_oah_4001-08_reflection_2020-06-15T10h13m.knc',
 'hzb_20200602_oah_4001-08\measurements\hzb_20200602_oah_4001-08_transmission_2020-06-15T14h08m.knc']
```

### DataArray Attributes
#### General
##### Required
* `'unit'`: `str`, unit of the data, can be formatted with LaTeX e.g. `r"$\mu\mathrm{m}^{-1}$"`. Use empty string `""` 
for unitless data. 
* `'long_name'`: `str`, name of measurement e.g. `"UV/vis transmission"`

##### Optional
Only attributes which are specific to the `DataArray`, i.e. is not valid for all `DataArray`s in the `Dataset`. Any 
attributes which are valid for all `DataArray`s in the `Dataset` should be place in the `Dataset`.