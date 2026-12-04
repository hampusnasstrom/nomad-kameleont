from nomad.config.models.plugins import ParserEntryPoint


class KameleontParserEntryPoint(ParserEntryPoint):
    def load(self):
        from nomad_kameleont.parsers.parser import KameleontParser

        return KameleontParser(**self.model_dump())


parser_entry_point = KameleontParserEntryPoint(
    name='KameleontParser',
    description='Parser for Kameleont combinatorial library data (.knc files).',
    mainfile_name_re=r'.*\.knc$',
)
