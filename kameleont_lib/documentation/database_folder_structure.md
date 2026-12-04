# Folder structure
The described structure needs to be present to be able to be used as a database for Kameleont.
This goes for the NAS version in the same way as for a locally stored database.
An individual description of the folders can be found below.
The description of specific files can be found an the respective separate file.

## Tree view of structure
* `database\ `  
    * full_library_ID_1\
        * `derived_data\ `
        * `measurements\ `
        * `processes\ `
        * full_library_ID_1`.json`
    * full_library_ID_2\ 
        * `derived_data\ `
        * `measurements\ `
        * `processes\ `
        * full_library_ID_1`.json`
    * ...
        * ...
* `ingestion_failed\`
* `ingestion_pending\`
* `resources\`
    * `susbstrates.json`
    * `validUsers.json`
    
## `database`
Contains a subdirectory for each library, with the full library ID as folder name.
It is the folder containing the actual database. and should (ideally) only be written to by the `core`/`librarian` tool.
Reading (and if necessary copying) of files is permitted for every user.
### full_library_ID folders
Every full_library_ID folder contains a separate folder for measurements, processes and derived data (e.g. calculations) as well as a json file containing general information about the library.
The json file has the full library ID as a name (which ensures easy recognition in case it is found out of context).
The folders each contain only .knc (Kameleont Net CDF) files with the data of the specific type.

## `ingestion_pending`
If a file is requested to be ingested into the database, it is to be dropped into the `ingestion_pending` folder.
This folder is monitored by the `core`/`librarian`, which takes over the task of checking the validity of the file and sorting it in the right place of the database or rejecting it.

## `ingestion_failed`
Files that were not approved by the `core`/`librarian` are copied over to the `ingestion_failed` folder.
This is to ensure, that files that were accidentally moved (instead of copied, or completely unintended) will not be lost but can be retrieved from this location.

## `resources`
This folder contains files, that are required for the operation of the database.
Examples for these files for now are:
* `substrates.json`: containing information about substrates types, that are commonly used and have been predefined
* `validUsers.json`: containing a list of user names and their aliases that are valid users of the Kameleont