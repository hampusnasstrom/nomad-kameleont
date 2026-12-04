def test_schema_package_loads():
    from nomad_kameleont.schema_packages import schema_package_entry_point

    assert schema_package_entry_point.load() is not None
