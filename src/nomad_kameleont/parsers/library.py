import json

from nomad.parsing.parser import MatchingParser

from nomad_kameleont.parsers.references import (
    database_root,
    entry_reference,
    is_dataset_path,
)
from nomad_kameleont.schema_packages.schema_package import (
    HistoryEvent,
    KameleontLibrary,
    LayerProperty,
    LibraryComment,
    LibraryHistory,
    LibraryIdentifiers,
    LibraryLayer,
    LibraryRating,
    LibraryReview,
    PropertyDetermination,
)


def _properties(groups, archive, root, logger):
    for group, properties in groups.items():
        for name, value in properties.items():
            keyed = value.items() if isinstance(value, dict) else [(None, value)]
            for sub_key, determinations in keyed:
                parsed = []
                for item in determinations:
                    data = {
                        key: item[key]
                        for key in ('value_low', 'value_high', 'unit', 'source')
                        if key in item
                    }
                    if 'value' in item:
                        data['kind'] = 'list'
                        data['value'] = {'items': item['value']}
                    elif 'value_low' in item or 'value_high' in item:
                        data['kind'] = 'range'
                    if is_dataset_path(item.get('source')):
                        data['source_reference'] = entry_reference(
                            archive, root, item['source'], logger
                        )
                    parsed.append(PropertyDetermination(**data))
                yield LayerProperty(
                    group=group, name=name, sub_key=sub_key, determinations=parsed
                )


def _review_items(items):
    for item in items:
        if isinstance(item, list):
            yield from _review_items(item)
        else:
            yield item


class KameleontLibraryParser(MatchingParser):
    def parse(self, mainfile, archive, logger, child_archives=None):
        with open(mainfile, encoding='utf-8') as file:
            data = json.load(file)
        version = data.get('info_version')
        if version not in ('0.2', '1.0'):
            raise ValueError(f'Unsupported Kameleont library info_version: {version!r}')
        root = database_root(archive, 2, logger)
        identifiers = dict(data['identifiers'])
        identifiers['creation_datetime'] = identifiers.pop(
            'creation_datetime' if version == '0.2' else 'creation_date', None
        )
        history = {}
        for category in ('processes', 'measurements', 'derived_data'):
            events = []
            for item in data.get('history', {}).get(category, []):
                event = dict(item)
                event['datetime'] = event.pop(
                    'time' if version == '0.2' else 'datetime', None
                )
                if event.get('path'):
                    event['dataset'] = entry_reference(
                        archive, root, event['path'], logger
                    )
                events.append(HistoryEvent(**event))
            history[category] = events
        layers = []
        for item in data.get('layers', []):
            layer = dict(item)
            layer['properties'] = list(
                _properties(layer.get('properties', {}), archive, root, logger)
            )
            layers.append(LibraryLayer(**layer))
        review = data.get('review', {})
        archive.data = KameleontLibrary(
            info_version=version,
            identifiers=LibraryIdentifiers(**identifiers),
            history=LibraryHistory(**history),
            layers=layers,
            review=LibraryReview(
                comments=[
                    LibraryComment(**item)
                    for item in _review_items(review.get('comments', []))
                ],
                ratings=[
                    LibraryRating(**item)
                    for item in _review_items(review.get('ratings', []))
                ],
            ),
        )
