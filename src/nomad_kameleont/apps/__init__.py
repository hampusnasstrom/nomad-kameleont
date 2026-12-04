from nomad.config.models.plugins import AppEntryPoint
from nomad.config.models.ui import (
    App,
    Column,
    Dashboard,
    Layout,
    Menu,
    MenuItemHistogram,
    MenuItemPeriodicTable,
    MenuItemTerms,
    MenuItemVisibility,
    SearchQuantities,
    WidgetHistogram,
    WidgetPeriodicTable,
    WidgetTerms,
)

SCHEMA_MODULE = 'nomad_kameleont.schema_packages.schema_package'
LIBRARY = f'{SCHEMA_MODULE}.KameleontLibrary'

# Search quantity names for the library entries.
INSTITUTE = f'data.identifiers.institute#{LIBRARY}'
OWNER = f'data.identifiers.owner#{LIBRARY}'
LIBRARY_ID = f'data.identifiers.library_id#{LIBRARY}'
LIBRARY_NAME = f'data.identifiers.library_name#{LIBRARY}'
CREATION_DATETIME = f'data.identifiers.creation_datetime#{LIBRARY}'
EVENT_COUNT = f'data.event_count#{LIBRARY}'
PROCESS_NAMES = f'data.history.processes.name#{LIBRARY}'
MEASUREMENT_NAMES = f'data.history.measurements.name#{LIBRARY}'
DERIVED_DATA_NAMES = f'data.history.derived_data.name#{LIBRARY}'
LAYER_TYPE = f'data.layers.type#{LIBRARY}'
ELEMENTS = 'results.material.elements'

# The widget grid has a different number of columns for each breakpoint.
GRID_COLUMNS = {'sm': 12, 'md': 18, 'lg': 24, 'xl': 30, 'xxl': 36}


def layout(x, y, w, h):
    """Layout for a widget positioned on a 12-column grid, scaled per breakpoint."""
    layouts = {}
    for breakpoint, columns in GRID_COLUMNS.items():
        if breakpoint == 'sm':
            layouts[breakpoint] = Layout(x=0, y=y, w=12, h=h, minH=3, minW=3)
            continue
        scale = columns // 12
        layouts[breakpoint] = Layout(x=x * scale, y=y, w=w * scale, h=h, minH=3, minW=3)
    return layouts


app_entry_point = AppEntryPoint(
    name='KameleontApp',
    description='App for exploring Kameleont combinatorial libraries.',
    app=App(
        label='Kameleont',
        path='kameleont',
        category='Use cases',
        description='Explore Kameleont combinatorial thin-film libraries.',
        readme=(
            'Search Kameleont combinatorial libraries. Use the periodic table '
            'to find libraries containing specific elements, and the menu on '
            'the left to filter by owner, institute, layer type or the '
            'processes, measurements and derived data in the library history.'
        ),
        search_quantities=SearchQuantities(
            include=[f'data.*#{LIBRARY}', 'results.material.*']
        ),
        # EntryData.normalize sets entry_type to the section name.
        filters_locked={'entry_type': 'KameleontLibrary'},
        columns=[
            Column(search_quantity=LIBRARY_ID, label='Library ID', selected=True),
            Column(search_quantity=LIBRARY_NAME, label='Name', selected=True),
            Column(search_quantity=OWNER, label='Owner', selected=True),
            Column(search_quantity=INSTITUTE, label='Institute'),
            Column(
                search_quantity=CREATION_DATETIME,
                label='Creation date',
                selected=True,
            ),
            Column(search_quantity=EVENT_COUNT, label='Events', selected=True),
            Column(search_quantity='upload_create_time', label='Upload time'),
        ],
        menu=Menu(
            title='Filters',
            size='md',
            items=[
                Menu(
                    title='Library',
                    items=[
                        MenuItemTerms(
                            search_quantity=INSTITUTE, title='Institute', options=8
                        ),
                        MenuItemTerms(search_quantity=OWNER, title='Owner', options=8),
                        MenuItemTerms(
                            search_quantity=LIBRARY_ID, title='Library ID', options=0
                        ),
                        MenuItemTerms(
                            search_quantity=LIBRARY_NAME, title='Name', options=0
                        ),
                        MenuItemHistogram(
                            x=CREATION_DATETIME,
                            title='Creation date',
                            n_bins=30,
                            autorange=True,
                        ),
                        MenuItemHistogram(
                            x=EVENT_COUNT,
                            title='Number of events',
                            n_bins=20,
                            autorange=True,
                        ),
                    ],
                ),
                Menu(
                    title='Elements',
                    items=[MenuItemPeriodicTable(search_quantity=ELEMENTS)],
                ),
                Menu(
                    title='Layers',
                    items=[
                        MenuItemTerms(
                            search_quantity=LAYER_TYPE, title='Layer type', options=8
                        ),
                    ],
                ),
                Menu(
                    title='Library history',
                    items=[
                        MenuItemTerms(
                            search_quantity=PROCESS_NAMES,
                            title='Has process',
                            options=8,
                        ),
                        MenuItemTerms(
                            search_quantity=MEASUREMENT_NAMES,
                            title='Has measurement',
                            options=8,
                        ),
                        MenuItemTerms(
                            search_quantity=DERIVED_DATA_NAMES,
                            title='Has derived data',
                            options=8,
                        ),
                    ],
                ),
                MenuItemVisibility(title='Visibility'),
            ],
        ),
        dashboard=Dashboard(
            widgets=[
                WidgetPeriodicTable(
                    title='Elements',
                    search_quantity=ELEMENTS,
                    layout=layout(x=0, y=0, w=6, h=8),
                ),
                WidgetTerms(
                    title='Institutes',
                    search_quantity=INSTITUTE,
                    show_input=False,
                    layout=layout(x=6, y=0, w=3, h=4),
                ),
                WidgetTerms(
                    title='Owners',
                    search_quantity=OWNER,
                    layout=layout(x=9, y=0, w=3, h=4),
                ),
                WidgetTerms(
                    title='Processes',
                    search_quantity=PROCESS_NAMES,
                    layout=layout(x=6, y=4, w=3, h=4),
                ),
                WidgetTerms(
                    title='Measurements',
                    search_quantity=MEASUREMENT_NAMES,
                    layout=layout(x=9, y=4, w=3, h=4),
                ),
                WidgetHistogram(
                    title='Library creation date',
                    x=CREATION_DATETIME,
                    n_bins=30,
                    autorange=True,
                    layout=layout(x=0, y=8, w=6, h=5),
                ),
                WidgetHistogram(
                    title='Events per library',
                    x=EVENT_COUNT,
                    n_bins=20,
                    autorange=True,
                    layout=layout(x=6, y=8, w=3, h=5),
                ),
                WidgetTerms(
                    title='Layer types',
                    search_quantity=LAYER_TYPE,
                    show_input=False,
                    layout=layout(x=9, y=8, w=3, h=5),
                ),
            ]
        ),
    ),
)
