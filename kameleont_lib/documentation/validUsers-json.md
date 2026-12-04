# `validUsers.json`
This file contains information about valid users for the Kameleont.
It will be read by the `core`/`librarian` to give acces to the database and supply a list of users to pick from as e.g. owner of a library. 

The top level structure of this file is a list (`[ ]`).
Each item in this list is a dict(`{ }`), representing one user.
The keys in this dict are:
* `name`: Full name of the user; First name(s) first; Separated by spaces; As a string
* `alias`: HZB IT ID (formerly 3 letters, but apparently not anymore); As a string