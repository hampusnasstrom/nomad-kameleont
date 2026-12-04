import importlib

import pytest
from nomad.metainfo.elasticsearch_extension import (
    create_dynamic_quantity_annotation,
)

from nomad_kameleont.apps import (
    LIBRARY,
    app_entry_point,
)
from nomad_kameleont.schema_packages.schema_package import KameleontLibrary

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


def test_schema_names_match_sections():
    assert LIBRARY == KameleontLibrary.m_def.qualified_name()


def is_searchable(quantity):
    """Resolves `data.<path>#<schema>` in the schema and applies NOMAD's rule for
    dynamically searchable quantities (scalar, supported type)."""
    path, schema = quantity.split('#')
    module_name, class_name = schema.rsplit('.', 1)
    section = getattr(importlib.import_module(module_name), class_name).m_def
    *sub_sections, name = path.removeprefix('data.').split('.')
    for sub_section in sub_sections:
        section = section.all_sub_sections[sub_section].sub_section
    return create_dynamic_quantity_annotation(section.all_quantities[name]) is not None


@pytest.mark.parametrize('quantity', app_quantities())
def test_app_quantity_is_searchable(quantity):
    assert is_searchable(quantity)


def test_search_context_is_libraries_only():
    assert app.filters_locked == {'entry_type': KameleontLibrary.m_def.name}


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
        'Has measurement',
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
        f'data.history.measurements.name#{LIBRARY}',
        f'data.identifiers.institute#{LIBRARY}',
    } <= searched
    for widget in app.dashboard.widgets:
        assert set(widget.layout) == {'sm', 'md', 'lg', 'xl', 'xxl'}
