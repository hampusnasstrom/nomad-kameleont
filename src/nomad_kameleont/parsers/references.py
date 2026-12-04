from pathlib import PurePosixPath

from nomad.utils import generate_entry_id


def database_root(archive, depth, logger):
    metadata = archive.metadata
    if not metadata or not metadata.upload_id or not metadata.mainfile:
        logger.warning('Cannot create Kameleont references without upload metadata')
        return None
    mainfile = PurePosixPath(metadata.mainfile)
    # The database root may be the upload root itself (parents[depth - 1] == '.').
    if mainfile.is_absolute() or '..' in mainfile.parts or len(mainfile.parts) < depth:
        logger.warning(
            'Cannot determine Kameleont database root from mainfile',
            mainfile=metadata.mainfile,
        )
        return None
    return mainfile.parents[depth - 1]


def entry_reference(archive, root, path, logger):
    if root is None:
        return None
    if not isinstance(path, str) or not path:
        logger.warning('Invalid Kameleont reference path', path=path)
        return None
    path = path.replace('\\', '/')
    target = PurePosixPath(path)
    if (
        target.is_absolute()
        or '..' in target.parts
        or not target.parts
        or ':' in target.parts[0]
    ):
        logger.warning('Invalid Kameleont reference path', path=path)
        return None
    mainfile = (root / target).as_posix()
    entry_id = generate_entry_id(archive.metadata.upload_id, mainfile)
    return f'../upload/archive/{entry_id}#/data'


def is_dataset_path(path):
    if not isinstance(path, str):
        return False
    normalized = path.replace('\\', '/')
    return '/' in normalized and normalized.lower().endswith('.knc')
