from nomad.config.models.plugins import SchemaPackageEntryPoint


class KameleontSchemaPackageEntryPoint(SchemaPackageEntryPoint):
    def load(self):
        from nomad_kameleont.schema_packages.schema_package import m_package

        return m_package


schema_package_entry_point = KameleontSchemaPackageEntryPoint(
    name='KameleontSchemaPackage',
    description='Schemas for Kameleont combinatorial libraries and their data.',
)
