import json
import os
from datetime import datetime
from typing import List, Union
import xarray as xr
from xarray import Dataset

from kExceptions import KameleontStoragePathError, KameleontUserError
from kInfoJsonCommands import _create_library_info_dict, insert_into_json, LibraryComment, LibraryRating, LibraryLayer


def generate_knc_path(knc_dataset: Dataset) -> str:
    library_id = knc_dataset.attrs['library_id']
    data_type = knc_dataset.attrs['type']
    knc_filename = generate_knc_filename(knc_dataset)
    return os.path.join(library_id, data_type, knc_filename)


def generate_knc_filename(knc_dataset: Dataset) -> str:
    library_id = knc_dataset.attrs['library_id']
    knc_time = datetime.strptime(knc_dataset.attrs['datetime'], '%Y-%m-%dT%H:%M:%S.%f')
    return library_id + '_' + knc_dataset.name + '_' + knc_time.strftime('%Y-%m-%dT%Hh%Mm%Ss%fus') + '.knc'


def generate_library_id(institute: str, creation_date: datetime, owner: str, library_name: str):
    return '%s_%s_%s_%s' % (institute, creation_date.strftime('%Y%m%d'), owner, library_name)


class DbInterface:
    """
    Class for interfacing with the Kameleont Database.
    """

    def __init__(self, user: str, storage_path: str):
        """
        Init method for DbInterface class.

        :param user: ID of user of the interface
        :type user: str
        :param storage_path: Path to storage location
        :type storage_path: str
        """
        self.expected_folders = ['database', 'ingestion_pending', 'ingestion_failed', 'resources']
        self._storage_path = storage_path
        self._db_path = os.path.join(self._storage_path, 'database')  # Path to database folder
        if not self._is_valid_storage_path(storage_path):
            raise KameleontStoragePathError('Not a valid storage path')
        self._ingest_path = os.path.join(self._storage_path, 'ingestion_pending')
        if not self._is_valid_user(user):
            raise KameleontUserError('Not a valid user')
        self._user = user

    def get_user(self) -> str:
        return self._user

    def get_storage_path(self) -> str:
        return self._storage_path

    def create(self, library_name: str, owner: str, institute: str, creation_datetime: datetime = None,
               parent: str = None,
               update_items: List[Union[LibraryComment, LibraryRating, LibraryLayer]] = None) -> None:
        """
        Method for creating new library in database.

        :param library_name: Short name for library, typically substrate number e.g. 4001-4. Used to create unique ID.
        :type library_name: str
        :param owner: Intended owner of the sample. Used to create unique ID.
        :type owner: str
        :param institute: Abbreviation of institute where sample is created. Used to create unique ID.
        :type institute: str
        :param creation_datetime: Creation date and time as datetime object. If None, current time is used.
         Used to create unique ID.
        :type creation_datetime: datetime
        :param parent: Library ID of parent if one exists, otherwise None.
        :type parent: str
        :param update_items: List of comments, ratings and layers
        :type update_items: List[Union[LibraryComment, LibraryRating, LibraryLayer]]
        :return: None
        """
        if creation_datetime is None:
            # Use current time
            creation_datetime = datetime.now()
        # TODO: Check institute and owner
        library_id = generate_library_id(institute, creation_datetime, owner, library_name)
        if self.library_exists(library_id):
            raise ValueError('Library %s already exists in the database' % library_id)
        else:
            info_dict = _create_library_info_dict(library_id=library_id)
            info_dict['identifiers'].update({
                "library_name": library_name,
                "owner": owner,
                "institute": institute,
                "creation_datetime": creation_datetime.strftime('%Y-%m-%dT%H:%M:%S.%f'),
                "parent": parent,
            })
        if update_items is None:
            update_items = []
        for update_item in update_items:
            if update_item.library_id != library_id:
                raise ValueError("Library ID for update item does not match library id of library")
            info_dict = insert_into_json(json_dict=info_dict, update_item=update_item)
        with open(os.path.join(self._ingest_path, library_id + '.json'), 'w') as json_file:
            json.dump(info_dict, json_file, indent=4)

    def library_exists(self, library_id: str) -> bool:
        """
        Method for checking if sample library exists.

        :param library_id: Unique ID of sample library
        :type library_id: str
        :return: If sample library exists or not
        :rtype: bool
        """
        if library_id in os.listdir(self._db_path):
            return os.path.isdir(os.path.join(self._db_path, library_id))
        else:
            return False

    def get_all_libraries(self) -> List[str]:
        """
        Method for getting the unique ID of all libraries in the database.

        :return: List of library IDs sorted by recent date first
        :rtype: List[str]
        """
        # Use second argument ([1]) of walks first step (next) to get all directories in self._db_path
        libraries = next(os.walk(self._db_path))[1]
        # Sort list in reverse order
        libraries.sort(reverse=True)
        return libraries

    def get_library_info(self, library_id: str) -> dict:
        """
        Method for getting the content of the library_id.json file belonging to a given library.

        :param library_id: Unique ID of sample library
        :type library_id: str
        :return: Dictionary with the content of the library_id.json file
        :rtype: dict
        """
        if self.library_exists(library_id):
            with open(os.path.join(self._db_path, library_id, library_id + '.json'), 'r') as json_file:
                info_dict = json.load(json_file)
                return info_dict
        else:
            raise AttributeError  # TODO: Change to custom exception

    def get_knc_attributes(self, knc_file_path: str) -> dict:
        """
        Method for reading all attributes from the dataarray stored in a *.knc-file.

        :param knc_file_path: Path to the *.knc-file relative to the database
        :type knc_file_path: str
        :return: Attributes of the *.knc-file
        :rtype: dict
        """
        full_path = os.path.join(self._db_path, knc_file_path)
        with xr.open_dataset(full_path) as knc_file:
            return knc_file.attrs

    def get_valid_users(self) -> List[dict]:
        """
        Method for getting valid users.

        :return: The valid users as a list of dicts with keys 'name' and 'alias'
        :rtype: List[dict]
        """
        with open(os.path.join(self._storage_path, 'resources', 'validUsers.json'), 'r', encoding='utf-8') as json_file:
            data = json.load(json_file)
        return data

    def _is_valid_user(self, alias) -> bool:
        valid_users = self.get_valid_users()
        aliases = [user['alias'] for user in valid_users]
        return alias in aliases

    def _is_valid_storage_path(self, storage_path) -> bool:
        try:
            for folder in self.expected_folders:
                if not os.path.isdir(os.path.join(storage_path, folder)):
                    return False
            if not os.path.isfile(os.path.join(storage_path, 'resources', 'validUsers.json')):
                return False
            if not os.path.isfile(os.path.join(storage_path, 'resources', 'substrates.json')):
                return False
            return True
        except OSError as e:
            raise KameleontStoragePathError('Not a valid storage path, OS error: %s' % e.strerror)

    def get_substrates(self) -> List[dict]:
        """
        Method for getting substrates.

        :return: The substrates as a list of dicts
        :rtype: List[dict]
        """
        with open(os.path.join(self._storage_path, 'resources', 'substrates.json'), 'r', encoding='utf-8') as json_file:
            data = json.load(json_file)
        return data

    def put_substrate(self, substrate: dict) -> List[dict]:
        """
        Method for putting substrate.

        :return: The substrate to add to the saved substrates
        :rtype: None
        """
        with open(os.path.join(self._storage_path, 'resources', 'substrates.json'), 'r', encoding='utf-8') as json_file:
            data = json.load(json_file)
        data.append(substrate)
        with open(os.path.join(self._storage_path, 'resources', 'substrates.json'), 'w', encoding='utf-8') as json_file:
            json.dump(data, json_file, indent=4)
        return data

    def new_batch(self) -> int:
        """
        Method for creating a new batch and returning the number of it.

        :return: The batch number of the new batch
        :rtype: int
        """
        try:
            with open(os.path.join(self._storage_path, 'resources', 'batch_number.json'), 'r',
                      encoding='utf-8') as json_file:
                data = json.load(json_file)
            next_batch = data['last_batch'] + 1
            data['last_batch'] = next_batch
        except FileNotFoundError:
            next_batch = 1
            data = {"last_batch": next_batch}
        with open(os.path.join(self._storage_path, 'resources', 'batch_number.json'), 'w',
                  encoding='utf-8') as json_file:
            json.dump(data, json_file, indent=4)
        return next_batch


if __name__ == "__main__":
    # Testing:
    interface = DbInterface('oah', storage_path=r'D:\testing')
    interface.create(library_name='4001-4', owner='oah', institute='hzb')
