"""Manufacturer rule, statement parsing, paper and author rows, yearly ties and validation of the disclosed-ties tables."""
import ast
import inspect
import re

from kolproject.common import read_csv, write_csv
from kolproject.extensions import base, cli
from kolproject.extensions import industry as ind
from kolproject.extensions.base import new_rows

CORE, OTHER = '1000000001', '1000000002'
BATCH = {'source_id': 'industry:test', 'retrieved_at_utc': '2026-11-20T00:00:00Z'}
AUTHORS = [{'last': 'Quill', 'fore': 'Ada B', 'initials': 'AB', 'collective': '', 'affiliations': ['Example University']},
           {'last': 'Marsh', 'fore': 'Cyril', 'initials': 'C', 'collective': '', 'affiliations': ['Kite, a Gilead Company']},
           {'last': 'Tern', 'fore': 'Dora', 'initials': 'D', 'collective': '', 'affiliations': []}]


def test_tables_are_pubmed_only_and_no_payment_module_is_imported():
    assert ind.TABLES == ['publication_industry_disclosures', 'core_author_publication_industry_ties',
                          'core_hcp_disclosed_ties_by_year', 'new_publication_industry_disclosures',
                          'universe_author_publication_industry_ties', 'core_hcp_new_paper_ties']
    assert not [t for t in ind.TABLES if re.search('ownership|payment|research|ties_summary', t)]
    assert set(ind.COLUMNS) == set(ind.KEYS) == set(ind.PROVENANCE) == set(ind.FINGERPRINTS) == set(ind.TABLES)
    sources = {c['source'] for t in ind.TABLES for c in ind.COLUMNS[t]()}
    assert sources == {'pubmed', 'project'}
    tree = ast.parse(inspect.getsource(ind))
    relative = [node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.level]
    absolute = [node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and not node.level]
    absolute += [alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names]
    assert relative == ['base']
    assert not [name for name in absolute if re.search('payments|volume_billing|kolproject', name)]
    for gone in ['YEARS', 'RELEASE_DATE', 'cart_products', 'archive_url', 'research_links', 'to_cents', 'usd', 'scan']:
        assert not hasattr(ind, gone)


def test_names_the_agent_imports_keep_their_values():
    assert list(ind.CART_MANUFACTURERS) == list(ind.GROUP_COLUMNS) == [
        'Kite/Gilead', 'Bristol Myers Squibb/Celgene/Juno', 'Novartis', 'Janssen/Johnson & Johnson', 'Legend Biotech',
        'Autolus', 'bluebird bio/2seventy bio']
    assert list(ind.GROUP_COLUMNS.values()) == ['kite_gilead', 'bms_celgene_juno', 'novartis', 'janssen_jnj', 'legend',
                                                'autolus', 'bluebird_2seventy']
    assert ind.CART_MANUFACTURERS['Kite/Gilead'] == r'\bkite\b|\bgilead\b'


def test_manufacturer_rule():
    assert ind.manufacturers_named('Kite Pharma, Inc.') == ['Kite/Gilead']
    assert ind.manufacturers_named('E.R. Squibb & Sons, L.L.C.') == ['Bristol Myers Squibb/Celgene/Juno']
    assert ind.manufacturers_named('Janssen Research & Development, LLC') == ['Janssen/Johnson & Johnson']
    assert ind.manufacturers_named('Legend Biotech USA Inc.') == ['Legend Biotech']
    assert ind.manufacturers_named('2seventy bio, Inc.') == ['bluebird bio/2seventy bio']
    assert ind.manufacturers_named('Kitestring Holdings') == [] and ind.manufacturers_named('Legendary Devices') == []
    assert ind.manufacturers_named('Fees from Novartis and Autolus.') == ['Novartis', 'Autolus']
    assert ind.manufacturers_named('') == []


def test_statement_parsing():
    statement = ('A.B.Q. and C.M. received consulting fees from Kite and Novartis; C.M. is employed by Example Co. '
                 'D.T. reports honoraria from Pfizer. The remaining authors declare no competing interests.')
    assert ind.author_tie(statement, AUTHORS, 0) == ('author_named', ['Kite/Gilead', 'Novartis'])
    assert ind.author_tie(statement, AUTHORS, 2) == ('author_named', [])
    run_on = 'ABQ: advisory board for Example Co CM: consultancy for Janssen'
    assert ind.author_tie(run_on, AUTHORS, 0) == ('author_named', [])
    assert ind.author_tie(run_on, AUTHORS, 1) == ('author_named', ['Janssen/Johnson & Johnson'])
    assert ind.author_tie('C.M. reports fees from Celgene.', AUTHORS, 0) == ('author_not_named', [])
    assert ind.author_tie('Some authors consult for Kite.', AUTHORS, 0) == ('not_structured', [])
    assert ind.author_tie('The authors declare no conflicts.', AUTHORS, 0) == ('no_cart_manufacturer', [])
    assert ind.author_tie('', AUTHORS, 0) == ('no_statement', [])
    assert ind.locate(AUTHORS, '2', 'Marsh') == (1, 'position_and_surname')
    assert ind.locate(AUTHORS, '9', 'Tern') == (2, 'unique_surname')


def test_paper_and_author_rows():
    article = {'coi': 'C.M. is an employee of Kite.', 'authors': AUTHORS, 'revised': '2025-01-02'}
    paper = ind.paper_row('100', article, BATCH)
    assert paper['coi_cart_manufacturers'] == 'Kite/Gilead' and paper['industry_coauthorship'] == '1'
    assert paper['industry_affiliation_authors'] == '1' and paper['coi_statement'] == article['coi']
    link = {'npi': CORE, 'pmid': '100', 'author_position': '1', 'last_name_as_indexed': 'Quill'}
    row = ind.author_row(link, article, BATCH)
    assert (row['statement_status'], row['named_in_statement'], row['named_with_cart_manufacturer']) == ('author_not_named', '0', '0')
    missing = ind.paper_row('101', None, BATCH)
    assert missing['pubmed_record_status'] == 'not_returned' and missing['coi_statement_present'] == ''
    assert ind.author_row({**link, 'pmid': '101'}, None, BATCH)['named_with_cart_manufacturer'] == ''
    tracked = [c['column'] for c in ind.paper_columns() if not c['restricted']]
    assert 'coi_statement' not in tracked and 'coi_statement_present' in tracked


def test_author_name_forms():
    authors = [{'last': 'de Nully Brown', 'fore': 'Ada', 'initials': 'A', 'collective': '', 'affiliations': []},
               {'last': 'Quill', 'fore': 'Bo T', 'initials': 'BT', 'collective': '', 'affiliations': []},
               {'last': 'Myers', 'fore': 'Cy', 'initials': 'C', 'collective': '', 'affiliations': []}]
    statement = 'Quill: honoraria from Kite; Brown: advisory board for Legend. Cy Myers reports none.'
    assert ind.author_tie(statement, authors, 1) == ('author_named', ['Kite/Gilead'])
    assert ind.author_tie(statement, authors, 0) == ('author_named', ['Legend Biotech'])
    assert ind.author_tie('B. Quill consults for Jansssen.', authors, 1) == ('author_named', ['Janssen/Johnson & Johnson'])
    assert ind.author_tie('A.B. consults for Bristol Myers Squibb.', authors, 2) == ('not_structured', [])
    assert ind.manufacturers_named('a legend of the field') == []


def test_parse_articles_reads_statement_authors_and_revision():
    xml = (b'<PubmedArticleSet><PubmedArticle><MedlineCitation><PMID>100</PMID>'
           b'<DateRevised><Year>2025</Year><Month>01</Month><Day>02</Day></DateRevised>'
           b'<Article><AuthorList><Author><LastName>Quill</LastName><ForeName>Ada B</ForeName><Initials>AB</Initials>'
           b'<AffiliationInfo><Affiliation>Example University</Affiliation></AffiliationInfo></Author></AuthorList></Article>'
           b'<CoiStatement>A.B.Q. consults for  Kite.</CoiStatement></MedlineCitation></PubmedArticle></PubmedArticleSet>')
    parsed = ind.parse_articles(xml)
    assert parsed['100']['coi'] == 'A.B.Q. consults for Kite.' and parsed['100']['revised'] == '2025-01-02'
    assert parsed['100']['kind'] == 'journal_article'
    assert parsed['100']['authors'] == [{'last': 'Quill', 'fore': 'Ada B', 'initials': 'AB', 'collective': '',
                                         'affiliations': ['Example University']}]


def test_core_new_rows():
    links = [{'npi': OTHER, 'pmid': '1', 'link_table': 'universe_authorships', 'statement_status': 'author_named',
              'named_with_cart_manufacturer': '1', 'cart_manufacturers_named_for_author': 'Autolus',
              'own_affiliation_cart_manufacturer': '0', 'retrieved_at_utc': 'T'},
             {'npi': CORE, 'pmid': '2', 'link_table': 'new_authorships', 'statement_status': 'no_statement',
              'named_with_cart_manufacturer': '', 'cart_manufacturers_named_for_author': '',
              'own_affiliation_cart_manufacturer': '0', 'retrieved_at_utc': 'T'}]
    new = ind.core_new_rows(links, {CORE})
    assert [(r['npi'], r['new_paper_links'], r['new_paper_undetermined']) for r in new] == [(CORE, '1', '1')]
    assert new[0]['new_paper_disclosed_cart_manufacturer_groups'] == ''


def test_ties_by_year():
    links = [{'npi': CORE, 'pmid': '1', 'statement_status': 'author_named', 'named_with_cart_manufacturer': '1',
              'cart_manufacturers_named_for_author': 'Novartis', 'retrieved_at_utc': 'T'},
             {'npi': CORE, 'pmid': '2', 'statement_status': 'no_statement', 'named_with_cart_manufacturer': '',
              'cart_manufacturers_named_for_author': '', 'retrieved_at_utc': 'T'}]
    ties = ind.ties_by_year(links, {'1': '2023', '2': '2023'})
    assert len(ties) == 1 and ties[0]['held_papers'] == '2' and ties[0]['papers_determinable'] == '1'
    assert ties[0]['papers_named_with_novartis'] == '1' and ties[0]['papers_named_with_kite_gilead'] == '0'
    assert [r['publication_year'] for r in ind.ties_by_year(links, {'1': '2023', '2': '2024'})] == ['2023', '2024']


def test_new_rows_drops_published_and_internal_duplicates():
    rows = [{'npi': OTHER, 'pmid': '1'}, {'npi': OTHER, 'pmid': '1'}, {'npi': OTHER, 'pmid': '2'}]
    kept, dropped = new_rows(rows, ['npi', 'pmid'], {(OTHER, '2')})
    assert kept == [rows[0]] and dropped == 2


def test_fingerprint_ignores_row_order_and_sees_every_cell():
    rows = [{'npi': '2', 'value': 'b'}, {'npi': '1', 'value': 'a'}]
    assert ind.fingerprint(rows, ['npi']) == ind.fingerprint(rows[::-1], ['npi'])
    assert ind.fingerprint(rows, ['npi']) != ind.fingerprint([rows[0], {**rows[1], 'value': 'c'}], ['npi'])


def test_retired_local_files_are_not_logged_or_hashed(tmp_path, monkeypatch):
    interim = tmp_path / 'interim'
    for module in (base, cli):
        monkeypatch.setattr(module, 'INTERIM', interim)
        monkeypatch.setattr(module, 'RESTRICTED', interim / 'restricted_terms')
    monkeypatch.setattr(base, 'RAW', tmp_path / 'raw')
    for name in ['open_payments_2019', 'kept_input']:
        base.dump(interim / 'local_inputs' / 'industry' / f'{name}.json',
                  {'source_id': f'industry:local:{name}', 'retrieved_at_utc': '2026-11-20T00:00:00Z'})
    assert [r['source_id'] for r in base.request_log('industry')] == ['industry:local:kept_input']
    assert base.retired(interim / 'industry' / 'scan_2019.json') and base.retired(interim / 'industry' / 'research_rows_2025.csv')
    assert not base.retired(interim / 'industry' / 'audit' / 'reads.py') and not base.retired(tmp_path / 'raw' / 'industry' / 'a.xml')
    published = {ind.PAPERS}
    assert cli.leftover(interim / 'local_inputs' / 'industry' / 'open_payments_2019.json', published)
    assert cli.leftover(interim / 'dictionary' / 'a_removed_table.json', published)
    assert cli.leftover(interim / 'restricted_terms' / 'a_removed_table__restricted.csv', published)
    assert not cli.leftover(interim / 'dictionary' / f'{ind.PAPERS}.json', published)
    assert not cli.leftover(interim / 'restricted_terms' / f'{ind.PAPERS}__restricted.csv', published)
    assert not cli.leftover(interim / 'metadata' / 'industry.json', published)


def fixture(tmp_path):
    """A Data/processed directory with every input of check() and consistent synthetic tables."""
    root = tmp_path / 'processed'
    write_csv(root / '2026-10-24' / 'hcp_divisions.csv', [{'npi': n, 'division': d} for n, d in [(CORE, 'core'), (OTHER, 'affiliate_A')]])
    write_csv(root / '2026-10-09' / 'hcps.csv', [{'npi': CORE, 'hcp_id': 'NPI' + CORE}])
    write_csv(root / '2026-10-09' / 'publications.csv', [{'pmid': '100', 'publication_year': '2024'}])
    write_csv(root / '2026-10-09' / 'authorships.csv', [{'npi': CORE, 'pmid': '100', 'author_position': '1', 'last_name_as_indexed': 'Quill'}])
    write_csv(root / ind.SNAPSHOT / 'new_publications.csv', [{'pmid': '200'}])
    write_csv(root / ind.SNAPSHOT / 'universe_authorships.csv', [{'npi': OTHER, 'pmid': '100', 'author_position': '2', 'last_name_as_indexed': 'Marsh'}])
    write_csv(root / ind.SNAPSHOT / 'new_authorships.csv', [{'npi': CORE, 'pmid': '200', 'author_position': '1', 'last_name_as_indexed': 'Quill'}])
    article = {'coi': 'A.B.Q. consults for Kite.', 'authors': AUTHORS, 'revised': '2025-01-02'}
    new_article = {'coi': 'A.B.Q. consults for Novartis.', 'authors': AUTHORS, 'revised': '2026-03-01'}
    papers = [ind.paper_row('100', article, BATCH)]
    links = [ind.author_row(read_csv(root / '2026-10-09' / 'authorships.csv')[0], article, BATCH)]
    ties = ind.ties_by_year(links, {'100': '2024'})
    new_papers = [ind.paper_row('200', new_article, BATCH)]
    uni_links = [{**ind.author_row(read_csv(root / ind.SNAPSHOT / 'universe_authorships.csv')[0], article, BATCH),
                  'link_table': 'universe_authorships', 'is_core': '0'},
                 {**ind.author_row(read_csv(root / ind.SNAPSHOT / 'new_authorships.csv')[0], new_article, BATCH),
                  'link_table': 'new_authorships', 'is_core': '1'}]
    core_new = ind.core_new_rows(uni_links, {CORE})
    for table, rows in zip(ind.TABLES, [papers, links, ties, new_papers, uni_links, core_new]):
        public = [c['column'] for c in ind.COLUMNS[table]() if not c['restricted']]
        write_csv(root / ind.SNAPSHOT / f'{table}.csv', [{k: r[k] for k in public} for r in rows], public)
    return root


def test_check_passes_and_catches_broken_tables(tmp_path, monkeypatch):
    root = fixture(tmp_path)
    tables = {t: read_csv(root / ind.SNAPSHOT / f'{t}.csv') for t in ind.TABLES}
    monkeypatch.setattr(ind, 'HEADLINE', ind.headline(tables))
    monkeypatch.setattr(ind, 'FINGERPRINTS', {t: ind.fingerprint(rows, ind.KEYS[t]) for t, rows in tables.items()})
    assert not {k: v for k, v in ind.check(root).items() if v}
    assert ind.HEADLINE['core_hcps_named_with_cart_manufacturer'] == 1 and ind.HEADLINE['non_core_npis_with_links'] == 1

    path = root / ind.SNAPSHOT / f'{ind.AUTHORS}.csv'
    rows = read_csv(path)
    write_csv(path, rows + rows, list(rows[0]))
    found = ind.check(root)
    assert found[f'industry_{ind.AUTHORS}_duplicate_keys'] == 1 and found['industry_headline_core_author_links'] == 1
    assert found['industry_ties_by_year_recompute'] == 1 and found['industry_ties_by_year_sums_equal_author_links'] > 0
    write_csv(path, [{**rows[0], 'named_with_cart_manufacturer': '0'}], list(rows[0]))
    assert ind.check(root)['industry_author_rows_consistent'] == 1
    write_csv(path, rows, list(rows[0]))

    paper_path = root / ind.SNAPSHOT / f'{ind.PAPERS}.csv'
    papers = read_csv(paper_path)
    write_csv(paper_path, [{**papers[0], 'pubmed_date_revised': '2025-01-03'}], list(papers[0]))
    found = {k: v for k, v in ind.check(root).items() if v}
    assert list(found) == [f'industry_{ind.PAPERS}_fingerprint']
    write_csv(paper_path, [{**papers[0], 'coi_cart_manufacturer_count': '2'}], list(papers[0]))
    assert ind.check(root)['industry_paper_counts_consistent'] == 1
    write_csv(paper_path, papers, list(papers[0]))

    new_path = root / ind.SNAPSHOT / f'{ind.NEW_PAPERS}.csv'
    new_rows_ = read_csv(new_path)
    write_csv(new_path, [{**new_rows_[0], 'pmid': '100'}], list(new_rows_[0]))
    found = ind.check(root)
    assert found['industry_paper_tables_overlap'] == 1 and found['industry_new_papers_not_new_publications'] == 1
    write_csv(new_path, new_rows_, list(new_rows_[0]))

    uni_path = root / ind.SNAPSHOT / f'{ind.UNIVERSE_AUTHORS}.csv'
    uni = read_csv(uni_path)
    write_csv(uni_path, uni + [{**uni[0], 'npi': CORE, 'is_core': '1'}], list(uni[0]))
    found = ind.check(root)
    assert found['industry_author_tables_overlap'] == 1 and found['industry_universe_links_not_link_tables'] == 1
    write_csv(uni_path, uni, list(uni[0]))
    assert not {k: v for k, v in ind.check(root).items() if v}

    ties_path = root / ind.SNAPSHOT / f'{ind.TIES_BY_YEAR}.csv'
    ties = read_csv(ties_path)
    write_csv(ties_path, [{**ties[0], 'held_papers': '3'}], list(ties[0]))
    found = ind.check(root)
    assert found['industry_ties_by_year_recompute'] == 1 and found['industry_ties_by_year_sums_equal_author_links'] == 1
    write_csv(ties_path, ties, list(ties[0]))

    core_new_path = root / ind.SNAPSHOT / f'{ind.CORE_NEW}.csv'
    core_new = read_csv(core_new_path)
    write_csv(core_new_path, [{**core_new[0], 'new_paper_links': '2'}], list(core_new[0]))
    assert ind.check(root)['industry_core_new_recompute'] == 1
    write_csv(core_new_path, core_new, list(core_new[0]))

    (root / '2026-10-09' / 'authorships.csv').unlink()
    assert ind.check(root) == {'industry_files_present': 1}


def test_check_reads_no_payment_snapshot(tmp_path, monkeypatch):
    """check() passes on a directory that has no 2026-11-11 folder and no payment table of 2026-11-19."""
    root = fixture(tmp_path)
    tables = {t: read_csv(root / ind.SNAPSHOT / f'{t}.csv') for t in ind.TABLES}
    monkeypatch.setattr(ind, 'HEADLINE', ind.headline(tables))
    monkeypatch.setattr(ind, 'FINGERPRINTS', {t: ind.fingerprint(rows, ind.KEYS[t]) for t, rows in tables.items()})
    assert not (root / '2026-11-11').exists() and not (root / '2026-11-19').exists()
    assert not {k: v for k, v in ind.check(root).items() if v}
