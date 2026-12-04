from pathlib import Path

import pytest


@pytest.fixture
def kameleont_fixture_root():
    return Path(__file__).parent / 'data' / 'fixture_v0_2'


@pytest.fixture
def kameleont_v1_root():
    return Path(__file__).parent / 'data' / 'fixture_v1'


@pytest.fixture
def local_kameleont_data():
    path = Path(__file__).parent / 'data' / 'kameleont_data'
    if not path.is_dir():
        pytest.skip('Full local Kameleont sample data is not available')
    return path
