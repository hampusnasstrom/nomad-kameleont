import pytest
from nomad.metainfo.elasticsearch_extension import entry_type

from nomad_kameleont.apps import (
    DATASET,
    LIBRARY,
    app_entry_point,
)
from nomad_kameleont.schema_packages.schema_package import (
    KameleontDataset,
    KameleontLibrary,
)

app = app_entry_point.app


def axis_quantity(axis):
    return axis if isinstance(axis, str) else axis.search_quantity


def menu_quantities(menu):
    for item in menu.items:
        if item.type == 'menu':
            yield from menu_quantities(item)
        elif item.type in ('terms', 'periodic_table'):
            yield item.search_quantity
        elif item.type == 'histogram':
            yield axis_quantity(item.x)


def widget_quantities(widget):
    if widget.type == 'histogram':
        return axis_quantity(widget.x)
    return widget.search_quantity


def app_quantities():
    quantities = [column.search_quantity for column in app.columns]
    quantities += menu_quantities(app.menu)
    quantities += [widget_quantities(widget) for widget in app.dashboard.widgets]
    return sorted({q for q in quantities if q.startswith('data.')})


def test_importing_app():
    assert app.label == 'Kameleont'
    assert app.path == 'kameleont'
    assert app.category == 'Use cases'


def test_entry_types_match_schema():
    from nomad_kameleont.apps import DATASET_ENTRY_TYPE, LIBRARY_ENTRY_TYPE
    from nomad_kameleont.schema_packages import schema_package

    assert LIBRARY_ENTRY_TYPE == schema_package.LIBRARY_ENTRY_TYPE
    assert DATASET_ENTRY_TYPE == schema_package.DATASET_ENTRY_TYPE


def test_schema_names_match_sections():
    assert LIBRARY == KameleontLibrary.m_def.qualified_name()
    assert DATASET == KameleontDataset.m_def.qualified_name()


@pytest.mark.parametrize('quantity', app_quantities())
def test_app_quantity_is_searchable(quantity):
    assert entry_type.get_dynamic_quantity(quantity) is not None


def test_search_context_covers_libraries_and_datasets():
    assert app.filters_locked == {
        'entry_type': ['Kameleont library', 'Kameleont dataset']
    }


def test_default_columns():
    selected = [column.label for column in app.columns if column.selected]
    assert selected == ['Library ID', 'Name', 'Owner', 'Creation date', 'Events']


def test_filters_requested_in_issue_are_available():
    titles = {
        item.title
        for submenu in app.menu.items
        if submenu.type == 'menu'
        for item in submenu.items
    }
    expected = {
        'Institute',
        'Owner',
        'Library ID',
        'Event type',
        'Event name',
        'Operator',
        'Layer type',
    }
    assert expected <= titles
    assert any(item.type == 'periodic_table' for item in app.menu.items[1].items)


def test_dashboard_widgets():
    widget_types = [widget.type for widget in app.dashboard.widgets]
    assert 'periodic_table' in widget_types
    searched = {widget_quantities(widget) for widget in app.dashboard.widgets}
    assert {
        'results.material.elements',
        f'data.type#{DATASET}',
        f'data.identifiers.institute#{LIBRARY}',
    } <= searched
    for widget in app.dashboard.widgets:
        assert set(widget.layout) == {'sm', 'md', 'lg', 'xl', 'xxl'}
