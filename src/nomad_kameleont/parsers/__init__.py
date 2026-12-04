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


class KameleontLibraryParserEntryPoint(ParserEntryPoint):
    def load(self):
        from nomad_kameleont.parsers.library import KameleontLibraryParser

        return KameleontLibraryParser(**self.model_dump())


library_parser_entry_point = KameleontLibraryParserEntryPoint(
    name='KameleontLibraryParser',
    description='Parser for Kameleont library metadata JSON.',
    mainfile_name_re=r'.*\.json$',
    mainfile_mime_re=r'(application/json|text/plain).*',
    mainfile_contents_dict={
        '__has_all_keys': ['info_version', 'identifiers'],
        'identifiers': {'__has_all_keys': ['library_id']},
    },
)
