import json
from datetime import datetime
from typing import List, Tuple
from numpy.core.multiarray import ndarray
from xarray import DataArray, Dataset


def make_dimension_array(dim_name: str, dim_values: ndarray, dim_units: str, dim_long_name: str) -> DataArray:
    """
    Creates and returns a DataArray for the dimensions of a Kameleont Dataset. Implemented to make sure, that the final
    Dataset follows the guidelines of a Dataset as described in the Kameleont documentation.

    :param dim_name: Name of the dimension in lower case without spaces
    :type dim_name: str
    :param dim_values: The coordinate values of the dimension
    :type dim_values: ndarray
    :param dim_units: unit of the data, can be formatted with LaTeX. Use empty string for unitless data.
    :type dim_units: str
    :param dim_long_name: Full name of the dimension
    :type dim_long_name: str
    :return: A DataArray for the dimension coordinates
    :rtype: DataArray
    """
    dim_name = dim_name.replace('.', '').replace(' ', '_').lower()
    return DataArray(
        data=dim_values,
        coords=[(dim_name, dim_values)],
        name=dim_name,
        attrs={
            'units': dim_units,
            'long_name': dim_long_name
        }
    )


def make_coordinate_array(coord_name: str, data: ndarray, data_long_name: str, data_units: str,
                          dims: List[DataArray], additional_attrs: dict = None) -> DataArray:
    """
    Creates and returns a DataArray for the coordinates of a Kameleont Dataset. Implemented to make sure, that the final
    Dataset follows the guidelines of a Dataset as described in the Kameleont documentation.

    :param coord_name:
    :type coord_name: str
    :param data:
    :type data: numpy.ndarray
    :param data_long_name:
    :type data_long_name: str
    :param data_units:
    :type data_units: str
    :param data_long_name:
    :type data_long_name: str
    :param dims:
    :type dims: List[DataArray]
    :param additional_attrs:
    :type additional_attrs: dict
    :return:
    :rtype: DataArray
    """
    if additional_attrs is None:
        additional_attrs = {}
    return DataArray(
        data=data,
        coords=dims,
        name=coord_name.replace('.', '').replace(' ', '_').lower(),
        attrs={
            "units": data_units,
            "long_name": data_long_name,
            **additional_attrs
        }
    )


def make_data_array(data_name: str, data: ndarray, x_dim: DataArray, y_dim: DataArray, data_units: str,
                    data_long_name: str, additional_dims: List[DataArray] = None,
                    additional_coords: List[DataArray] = None, additional_attrs: dict = None) -> DataArray:
    """
    Creates and returns a Kameleont DataArray. Implemented to make sure, that the final Dataset follows the guidelines
    of a Dataset as described in the Kameleont documentation.

    :param data_name:  TODO: Add description for variables
    :type data_name: str
    :param data:
    :type data: ndarray
    :param x_dim:
    :type x_dim: DataArray
    :param y_dim:
    :type y_dim: DataArray
    :param data_units:
    :type data_units: str
    :param data_long_name:
    :type data_long_name: str
    :param additional_dims:
    :type additional_dims: List[DataArray]
    :param additional_coords:
    :type additional_coords: List[DataArray]
    :param additional_attrs:
    :type additional_attrs: dict
    :return:
    :rtype: DataArray
    """
    if additional_dims is None:
        additional_dims = []
    if additional_coords is None:
        additional_coords = []
    if additional_attrs is None:
        additional_attrs = {}
    coords = {
        x_dim.name: x_dim,
        y_dim.name: y_dim
    }
    dims = [x_dim.name, y_dim.name]
    for dim in additional_dims:
        coords[dim.name] = dim
        dims.append(dim.name)
    for coord in additional_coords:
        coords[coord.name] = coord
    return DataArray(
        data=data,
        coords=coords,
        dims=dims,
        name=data_name.replace('.', '').replace(' ', '_').lower(),
        attrs={
            "units": data_units,
            "long_name": data_long_name,
            **additional_attrs
        }
    )


def make_dataset(data_arrays: List[DataArray], data_type: str, library_id: str, data_name: str, data_datetime: datetime,
                 operator: str, importing_user: str, comment: str = None, rating: Tuple[int, str] = None,
                 additional_attrs: dict = None, original_data: List[str] = None) -> Dataset:
    """
    Creates and returns a Kameleont Dataset. Implemented to make sure, that the final Dataset follows the guidelines
    of a Dataset as described in the Kameleont documentation.

    :param data_arrays:
    :type data_arrays: List[DataArray]
    :param data_type:
    :type data_type: str
    :param library_id:
    :type library_id: str
    :param data_name:
    :type data_name: str
    :param data_datetime:
    :type data_datetime: datetime
    :param operator:
    :type operator: str
    :param importing_user:
    :type importing_user: str
    :param comment:
    :type comment: str
    :param rating:
    :type rating: Tuple[int, str]
    :param additional_attrs:
    :type additional_attrs: dict
    :param original_data:list of paths (relative to database root) to the measurements, processes or derived data
        that the derived data is based on. Only valid for type derived_data.
    :type original_data: List[str]
    :return:
    :rtype: Dataset
    """
    if additional_attrs is None:
        additional_attrs = {}
    if comment is None:
        comment_list = []
    else:
        comment_list = json.dumps([{
            "comment": comment,
            "author": importing_user,
            "datetime": datetime.now().strftime('%Y-%m-%dT%H:%M:%S.%f')
        }])
    if rating is None:
        rating_list = []
    elif 0 < rating[0] < 6:
        rating_list = json.dumps([{
            "rating": rating[0],
            "comment": rating[1],
            "author": importing_user,
            "datetime": datetime.now().strftime('%Y-%m-%dT%H:%M:%S.%f')
        }])
    else:
        raise ValueError("Rating %d not value from 1 to 5" % rating)
    if data_type == "processes":
        pass
    elif data_type == "measurements":
        pass
    elif data_type == "derived_data":
        if original_data is None or len(original_data) == 0:
            raise ValueError('Argument original_data must be supplied for data type derived_data')
        else:
            # adding the original data to the additional_attrs dict to allow generic generation of the Dataset
            additional_attrs['original_data'] = ','.join(original_data)
    else:
        raise ValueError('%s is not a valid data type' % data_type)
    data_vars = {}
    for data_array in data_arrays:
        data_vars[data_array.name] = data_array
    return Dataset(
        data_vars=data_vars,
        attrs={
            "type": data_type,
            "library_id": library_id,
            "name": data_name.replace('.', '').replace(' ', '_').lower(),
            "datetime": data_datetime.strftime('%Y-%m-%dT%H:%M:%S.%f'),
            "operator": operator,
            "importing_user": importing_user,
            "comments": comment_list,
            "ratings": rating_list,
            **additional_attrs
        }
    )


if __name__ == "__main__":
    import numpy as np

    x_test = np.array([1, 2])
    y_test = np.array([3, 6])
    z_test = np.linspace(0, 1, 3)

    data1 = np.ones((2, 2, 3))
    data2 = np.zeros((2, 2, 3))
    an_x_dim = make_dimension_array(dim_name='x', dim_values=x_test, dim_units='mm', dim_long_name='x position')
    a_y_dim = make_dimension_array(dim_name='y', dim_values=y_test, dim_units='mm', dim_long_name='y position')
    another_dim = make_dimension_array(dim_name='z', dim_values=z_test, dim_units='', dim_long_name='another dimension')
    coord_test = np.linspace(0, 3, 4).reshape((2, 2))
    coord_test_array = make_coordinate_array(coord_name='time', data=coord_test, dims=[an_x_dim, a_y_dim],
                                             data_units='s', data_long_name='Some data for testing',
                                             additional_attrs={})
    data_array_1 = make_data_array(data_name='data1', data=data1, x_dim=an_x_dim, y_dim=a_y_dim,
                                   additional_dims=[another_dim], additional_coords=[coord_test_array], data_units='K',
                                   data_long_name='Some data for testing', additional_attrs={})
    data_array_2 = make_data_array(data_name='data2', data=data2, x_dim=an_x_dim, y_dim=a_y_dim,
                                   additional_dims=[another_dim], data_units='J',
                                   data_long_name='Some more data for testing', additional_attrs={})
    dataset = make_dataset(data_arrays=[data_array_1, data_array_2], data_type='measurements', library_id='some_id',
                           data_name='my_test_measurement', data_datetime=datetime.now(), operator='oah',
                           importing_user='oah', comment="my test comment")
    print(dataset)
