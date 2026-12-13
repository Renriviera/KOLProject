"""Disclosed-ties part of the agent pack: build and checks on invented source tables, then every named query on the result.

The pack holds no CMS Open Payments data: the tests also check that no payment, research-payment or ownership table
or query exists. Every person and paper below is invented. The product and company-group names
are the public ones the pack is keyed on.
"""
import csv
import sqlite3

import pytest

from kolproject.agent import pack, pack_money, queries, queries_money
from kolproject.agent.packbase import PACK, SNAPSHOTS, create_table
from kolproject.agent.queries import QueryError

A, B, C, D, E, F = (f'100000000{k}' for k in range(1, 7))
PEOPLE = [(A, 'Ada', 'Stone', 'core', 1, 1), (B, 'Ben', 'Rivers', 'core', 1, 1), (C, 'Cy', 'Marsh', 'affiliates', 0, 1),
          (D, 'Dee', 'Flint', 'referring', 0, 2), (E, 'Eli', 'Wren', 'other', 0, None), (F, 'Fay', 'Holt', 'core', 1, 2)]
KITE, BMS, NOVARTIS, JANSSEN = 'Kite/Gilead', 'Bristol Myers Squibb/Celgene/Juno', 'Novartis', 'Janssen/Johnson & Johnson'
PRODUCTS = [('Kymriah', 'tisagenlecleucel', 'tisa-cel', NOVARTIS, None, 'CD19', 1, 'Q2042', '2017-08-30'),
            ('Yescarta', 'axicabtagene ciloleucel', 'axi-cel', KITE, None, 'CD19', 1, 'Q2041', '2017-10-18'),
            ('Tecartus', 'brexucabtagene autoleucel', 'brexu-cel', KITE, None, 'CD19', 1, 'Q2053', '2020-07-24'),
            ('Breyanzi', 'lisocabtagene maraleucel', 'liso-cel', BMS, None, 'CD19', 1, 'Q2054', '2021-02-05'),
            ('Abecma', 'idecabtagene vicleucel', 'ide-cel', BMS, 'bluebird bio/2seventy bio', 'BCMA', 0, 'Q2055', '2021-03-26'),
            ('Carvykti', 'ciltacabtagene autoleucel', 'cilta-cel', JANSSEN, 'Legend Biotech', 'BCMA', 0, 'Q2056', '2022-02-28'),
            ('Aucatzyl', 'obecabtagene autoleucel', 'obe-cel', 'Autolus', None, 'CD19', 0, None, '2024-11-08')]
EVENTS = [('2017-10-18', 'Yescarta', 'first_approval', 'Yescarta approved', 1, 1, None),
          ('2019-01-01', None, 'coding', 'Procedure codes start', 0, 1, None),
          ('2021-03-26', 'Abecma', 'first_approval', 'Abecma approved', 0, 0, None),
          ('2022-04-01', 'Yescarta', 'new_indication', 'Yescarta: second line', 1, 1, None)]
P1, P2, P3, P4, P9 = '90000001', '90000002', '90000003', '90000004', '90000009'
# Query names that existed while the pack held Open Payments data; none may be registered again.
REMOVED_QUERIES = ['payments_by_year', 'payments_by_product', 'payments_by_manufacturer', 'payments_monthly', 'top_paid_hcps',
                   'research_by_year', 'research_studies', 'ownership', 'ties_vs_payments']


def dims(con):
    """The core tables the disclosed-ties part reads, with invented people and places."""
    create_table(con, 'dim_community', [('community_id', 'int'), ('label', 'text'), ('short_label', 'text'), ('kind', 'text')],
                 [(1, 'North orbit (invented)', 'North orbit', 'named'), (2, 'Outside main network', 'Outside main network', 'isolated')],
                 primary_key=['community_id'])
    create_table(con, 'dim_hcp', [('npi', 'text'), ('name', 'text'), ('first_name', 'text'), ('last_name', 'text'), ('city', 'text'),
                                  ('state', 'text'), ('division', 'text'), ('division_group', 'text'), ('is_core', 'int'),
                                  ('community_id', 'int')],
                 [(npi, f'{first} {last}', first, last, 'Springfield', 'ZZ', group, group, core, community)
                  for npi, first, last, group, core, community in PEOPLE], primary_key=['npi'])
    create_table(con, 'dim_center', [('ccn', 'text'), ('name', 'text'), ('community_id', 'int')],
                 [('990001', 'North Invented Hospital', 1), ('990002', 'South Invented Hospital', 2)], primary_key=['ccn'])
    create_table(con, 'hcp_center', [('npi', 'text'), ('ccn', 'text')], [(A, '990001'), (B, '990001'), (C, '990001'), (D, '990002')])
    create_table(con, 'dim_product', [('brand', 'text'), ('generic', 'text'), ('short_name', 'text'), ('company_group', 'text'),
                                      ('partner', 'text'), ('target', 'text'), ('lymphoma_product', 'int'), ('hcpcs_code', 'text'),
                                      ('first_us_approval', 'text')], PRODUCTS, primary_key=['brand'])
    create_table(con, 'product_event', [('date', 'text'), ('brand', 'text'), ('event_type', 'text'), ('label', 'text'),
                                        ('lymphoma', 'int'), ('verified', 'int'), ('source_url', 'text')], EVENTS)


def paper(pmid, statement, groups='', returned=True):
    stated = statement == 1
    return {'pmid': pmid, 'pubmed_record_status': 'returned' if returned else 'not_returned', 'pubmed_record_type': 'journal_article' if returned else '',
            'coi_statement_present': statement if returned else '', 'coi_cart_manufacturers': groups,
            'coi_cart_manufacturer_count': len([g for g in groups.split(';') if g]) if stated else '', 'coi_no_conflict_wording': 0 if stated else '',
            'coi_names_authors': int(bool(groups)) if stated else '', 'industry_affiliation_authors': 0 if returned else '',
            'industry_coauthorship': 0 if returned else '', 'industry_affiliation_groups': ''}


def author(npi, pmid, status, named_in, named_with, groups='', own=0, link=None, core=None):
    row = {'npi': npi, 'pmid': pmid, 'author_position': 1, 'pubmed_author_located': 'position_and_surname' if status else 'record_not_returned',
           'statement_status': status, 'named_in_statement': named_in, 'named_with_cart_manufacturer': named_with,
           'cart_manufacturers_named_for_author': groups, 'own_affiliation_cart_manufacturer': own}
    return row if link is None else {**row, 'link_table': link, 'is_core': core}


CORE_AUTHORS = [author(A, P1, 'author_named', 1, 1, f'{KITE};{NOVARTIS}'), author(B, P1, 'author_not_named', 0, 0),
                author(A, P2, 'no_statement', '', ''), author(B, P3, 'no_cart_manufacturer', '', 0), author(A, P4, '', '', '', own='')]
UNIVERSE_AUTHORS = [author(C, P1, 'author_named', 1, 1, KITE, link='universe_authorships', core=0),
                    author(A, P9, 'author_named', 1, 1, KITE, own=1, link='new_authorships', core=1),
                    author(D, P9, 'author_not_named', 0, 0, link='new_authorships', core=0)]


def tie_year(npi, year, held, stated, readable, named, **groups):
    labels = ['kite_gilead', 'bms_celgene_juno', 'novartis', 'janssen_jnj', 'legend', 'autolus', 'bluebird_2seventy']
    return {'npi': npi, 'publication_year': year, 'held_papers': held, 'papers_with_coi_statement': stated, 'papers_determinable': readable,
            'papers_named_with_cart_manufacturer': named, **{f'papers_named_with_{g}': groups.get(g, 0) for g in labels}}


def sources():
    return {
        'publication_industry_disclosures': [paper(P1, 1, f'{KITE};{NOVARTIS}'), paper(P2, 0), paper(P3, 1), paper(P4, '', returned=False)],
        'new_publication_industry_disclosures': [paper(P9, 1, KITE)],
        'core_author_publication_industry_ties': CORE_AUTHORS, 'universe_author_publication_industry_ties': UNIVERSE_AUTHORS,
        'core_hcp_disclosed_ties_by_year': [tie_year(A, 2019, 1, 1, 1, 1, kite_gilead=1, novartis=1), tie_year(A, 2020, 1, 0, 0, 0),
                                            tie_year(A, 2021, 1, 0, 0, 0), tie_year(B, 2019, 1, 1, 1, 0), tie_year(B, 2021, 1, 1, 1, 0)],
        'publications': [{'pmid': P1, 'publication_year': 2019}, {'pmid': P2, 'publication_year': 2020},
                         {'pmid': P3, 'publication_year': 2021}, {'pmid': P4, 'publication_year': 2021}],
        'new_publications': [{'pmid': P9, 'publication_year': 2026}]}


@pytest.fixture
def con(tmp_path, monkeypatch):
    """A temporary pack: invented core tables, invented source CSVs, and the disclosed-ties tables built from them."""
    for table, rows in sources().items():
        with (tmp_path / f'{table}.csv').open('w', newline='', encoding='utf-8') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(dict.fromkeys(k for row in rows for k in row)), restval='')
            writer.writeheader()
            writer.writerows(rows)
    monkeypatch.setattr(pack_money, 'source', lambda snapshot, table: tmp_path / f'{table}.csv')
    con = sqlite3.connect(tmp_path / 'pack.sqlite', isolation_level=None)
    dims(con)
    pack_money.build(con)
    yield con
    con.close()


def failing(con):
    return {name: count for name, count in pack_money.check(con).items() if count}


def rows(con, name, **params):
    return queries.run(name, params, con=con)['rows']


def scoped(con, name, scope='community', ident='1', **params):
    return rows(con, name, scope=scope, id=ident, **params)


# ---------------------------------------------------------------- build and checks

def test_build_creates_every_table_and_passes_its_checks(con):
    counts = {t: con.execute(f'select count(*) from "{t}"').fetchone()[0] for t in pack_money.TABLES}
    assert counts == {'tie_paper': 5, 'tie_author_paper': 8, 'tie_author_group': 4, 'tie_hcp_year': 8, 'manufacturer': 7}
    assert failing(con) == {}
    assert {r[0] for r in con.execute('select name from pack_table')} >= set(pack_money.TABLES)


def test_build_makes_no_open_payments_table_and_reads_no_open_payments_source(con):
    made = {r[0] for r in con.execute("select name from sqlite_master where type = 'table'")}
    assert not {t for t in made if t.startswith('pay_') or t == 'ownership'}
    assert pack.forbidden_tables(con) == []
    read = ' '.join(table for _, table in pack_money.SRC.values()) + ' ' + ' '.join(r[0] for r in con.execute('select sources from pack_table'))
    assert not any(part in read for part in ('payment', 'ownership', 'research'))
    assert 'payments' not in SNAPSHOTS                        # the Open Payments snapshot is not an input of the pack any more
    con.execute('create table pay_general_year (npi text)')   # a payment table coming back is caught by name
    assert pack.forbidden_tables(con) == ['pay_general_year']
    con.execute('drop table pay_general_year')
    con.execute("update pack_table set sources = '2026-11-20/universe_ownership_interests_2019_2025' where name = 'tie_paper'")
    assert pack.forbidden_tables(con) == ['tie_paper']        # and by the source it was built from


def test_ties_cover_core_and_other_hcps_in_one_yearly_table(con):
    table = {(r[0], r[1]): r[2:] for r in con.execute('select * from tie_hcp_year')}
    assert table[A, 2019] == (1, 1, 1, 1, f'{KITE};{NOVARTIS}', 'published_core_table')
    assert table[A, 2021] == (1, 0, 0, 0, None, 'published_core_table')       # the record PubMed did not return
    assert table[A, 2026] == (1, 1, 1, 1, KITE, 'derived_from_author_links')   # a core HCP on a 2026 paper
    assert table[C, 2019] == (1, 1, 1, 1, KITE, 'derived_from_author_links')   # a non-core HCP on a held paper
    assert table[D, 2026] == (1, 1, 1, 0, None, 'derived_from_author_links')
    assert con.execute('select npi, pmid, manufacturer_group from tie_author_group order by pmid, npi, manufacturer_group').fetchall() == [
        (A, P1, KITE), (A, P1, NOVARTIS), (C, P1, KITE), (A, P9, KITE)]
    assert con.execute('select publication_year, paper_set, record_returned, statement_present, manufacturer_groups from tie_paper '
                       'where pmid in (?, ?) order by pmid', [P4, P9]).fetchall() == [(2021, 'held', 0, None, None), (2026, 'new_2026', 1, 1, KITE)]
    assert con.execute('select named_with_cart_manufacturer, statement_status from tie_author_paper where pmid = ?', [P2]).fetchone() == \
        (None, 'no_statement')                                                 # blank stays blank, never zero


def test_manufacturer_table_lists_each_group_with_its_products_only(con):
    assert [r[1] for r in con.execute('pragma table_info(manufacturer)')] == ['manufacturer_group', 'brands', 'partner_brands']
    table = {r[0]: r[1:] for r in con.execute('select * from manufacturer')}
    assert list(table) == pack_money.GROUPS
    assert table[KITE] == ('Yescarta;Tecartus', None)
    assert table[NOVARTIS] == ('Kymriah', None)
    assert table['bluebird bio/2seventy bio'] == (None, 'Abecma')


BREAKS = [
    (f"update tie_author_paper set npi = '1999999999' where npi = '{D}'", 'money_unknown_npi'),
    (f"update tie_author_paper set named_with_cart_manufacturer = 0, manufacturer_groups = null where npi = '{C}'", 'money_tie_author_named'),
    (f"update tie_hcp_year set papers = 9 where npi = '{C}'", 'money_tie_year_vs_links'),
    (f"update tie_hcp_year set papers_with_statement = 0 where npi = '{B}' and year = 2019", 'money_tie_year_vs_core_table'),
    (f"delete from tie_author_group where npi = '{A}' and pmid = '{P1}' and manufacturer_group = 'Novartis'", 'money_tie_group_rows'),
    ("delete from tie_paper where pmid = '" + P3 + "'", 'money_tie_author_orphans'),
    ('alter table tie_paper add column coi_statement text', 'money_free_text_columns'),
    (f"update tie_hcp_year set papers = -1 where npi = '{C}'", 'money_negative_values'),
    ("delete from manufacturer where manufacturer_group = 'Autolus'", 'money_manufacturer_groups'),
    ('drop table tie_author_group', 'money_missing_tables')]


@pytest.mark.parametrize('statement, check', BREAKS)
def test_check_catches_a_broken_table(con, statement, check):
    con.execute('savepoint broken')
    con.execute(statement)
    assert failing(con).get(check, 0) > 0
    con.execute('rollback to broken')
    assert failing(con) == {}


def test_card_facts_are_short_name_no_person_and_state_no_money(con):
    facts = pack_money.card_facts(con)
    assert {kind for kind, _ in facts} == {'hcp', 'community', 'center', 'manufacturer'}
    assert all(isinstance(ident, str) and 1 <= len(sentences) <= 3 for (_, ident), sentences in facts.items())
    text = ' '.join(s for sentences in facts.values() for s in sentences)
    assert not any(name in text for _, first, last, *_ in PEOPLE for name in (first, last))
    assert '$' not in text and not any(word in text.lower() for word in ('payment', 'paid', 'ownership', 'research'))
    assert facts[('hcp', A)] == ['Named with a CAR-T manufacturer in the conflict-of-interest statement of 2 of 4 linked papers, '
                                 'published 2019 to 2026: Kite/Gilead, Novartis.']
    assert ('hcp', B) not in facts and ('hcp', F) not in facts and ('hcp', E) not in facts
    assert facts[('community', '1')] == ["2 HCPs attached to this community are named with a CAR-T manufacturer in a paper's "
                                         'conflict-of-interest statement, 2017 to 2026.']
    assert facts[('center', '990001')][0].startswith('2 HCPs linked to this center are named with a CAR-T manufacturer')
    assert ('community', '2') not in facts and ('center', '990002') not in facts     # nobody there is named with a manufacturer
    assert facts[('manufacturer', KITE)] == ['Named with 2 HCPs in conflict-of-interest statements on 2 papers, 2017 to 2026.']
    assert facts[('manufacturer', NOVARTIS)] == ['Named with 1 HCP in conflict-of-interest statements on 1 paper, 2017 to 2026.']
    assert ('manufacturer', 'Legend Biotech') not in facts


# ---------------------------------------------------------------- queries: disclosed ties

def test_ties_by_year_and_by_manufacturer(con):
    assert scoped(con, 'ties_by_year') == [
        {'year': 2019, 'papers': 1, 'papers_with_statement': 1, 'papers_named': 1, 'hcps_named': 2},
        {'year': 2020, 'papers': 1, 'papers_with_statement': 0, 'papers_named': 0, 'hcps_named': 0},
        {'year': 2021, 'papers': 2, 'papers_with_statement': 1, 'papers_named': 0, 'hcps_named': 0},
        *({'year': year, 'papers': 0, 'papers_with_statement': 0, 'papers_named': 0, 'hcps_named': 0} for year in range(2022, 2026)),
        {'year': 2026, 'papers': 1, 'papers_with_statement': 1, 'papers_named': 1, 'hcps_named': 1}]
    assert scoped(con, 'ties_by_year', 'hcp', E) == []                         # no linked paper: nothing to say, not zero ties
    assert [r['year'] for r in scoped(con, 'ties_by_year', 'hcp', D)] == [2026]
    assert scoped(con, 'ties_by_manufacturer') == [
        {'manufacturer_group': KITE, 'hcps_named': 2, 'papers': 2, 'first_year': 2019, 'last_year': 2026},
        {'manufacturer_group': NOVARTIS, 'hcps_named': 1, 'papers': 1, 'first_year': 2019, 'last_year': 2019}]
    assert scoped(con, 'ties_by_manufacturer', 'community', '2') == []


def test_hcp_ties_papers_with_and_without_the_paper_table(con):
    bare = rows(con, 'hcp_ties_papers', npi=A)
    assert bare == [{'pmid': P9, 'title': None, 'journal': None, 'year': 2026, 'manufacturer_groups': KITE},
                    {'pmid': P1, 'title': None, 'journal': None, 'year': 2019, 'manufacturer_groups': f'{KITE}; {NOVARTIS}'}]
    assert rows(con, 'hcp_ties_papers', npi=B) == [] and len(rows(con, 'hcp_ties_papers', npi=A, n=1)) == 1
    con.execute('create table pub (pmid integer primary key, title text, journal text, year integer)')
    con.execute('insert into pub values (?, ?, ?, ?)', [int(P1), 'An invented paper', 'Invented Journal', 2019])
    full = rows(con, 'hcp_ties_papers', npi=A)
    assert [(r['pmid'], r['title'], r['journal']) for r in full] == [(P9, None, None), (P1, 'An invented paper', 'Invented Journal')]
    with pytest.raises(QueryError, match='find_entity'):
        rows(con, 'hcp_ties_papers', npi='1999999999')


# ---------------------------------------------------------------- queries: products, registry and parameters

def test_product_facts_and_events(con):
    assert [r['brand'] for r in rows(con, 'product_facts')] == [p[0] for p in PRODUCTS]
    assert rows(con, 'product_facts', brand='Abecma') == [dict(zip(['brand', 'generic', 'short_name', 'company_group', 'partner', 'target',
                                                                    'lymphoma_product', 'hcpcs_code', 'first_us_approval'], PRODUCTS[4]))]
    assert [(r['date'], r['brand'], r['verified']) for r in rows(con, 'product_events')] == [
        ('2017-10-18', 'Yescarta', 1), ('2019-01-01', None, 1), ('2021-03-26', 'Abecma', 0), ('2022-04-01', 'Yescarta', 1)]
    assert [r['label'] for r in rows(con, 'product_events', brand='Yescarta')] == ['Yescarta approved', 'Yescarta: second line']
    assert [r['brand'] for r in rows(con, 'product_events', lymphoma_only='yes')] == ['Yescarta', 'Yescarta']
    assert rows(con, 'product_events', brand='Aucatzyl') == []


MONEY_QUERIES = ['ties_by_year', 'ties_by_manufacturer', 'hcp_ties_papers', 'product_facts', 'product_events']


def test_every_query_is_registered_with_units_panel_sources_and_caveats():
    queries.load_parts()
    mine = {name: spec for name, spec in queries.REGISTRY.items() if spec['function'].__module__ == queries_money.__name__}
    assert sorted(mine) == sorted(MONEY_QUERIES)
    for name, spec in mine.items():
        names = [c['name'] for c in spec['columns']]
        assert spec['default_panel'] and spec['tables'] and spec['years'] and spec['skills'], name
        assert all(c in names for c in [spec['default_panel'].get('x'), *spec['default_panel'].get('y', [])] if c), name
        assert not any(c['unit'] == 'usd' or c['name'].endswith('_usd') for c in spec['columns']), name   # ties and products carry no dollars
        assert ('TIES' in spec['caveats']) == any(t.startswith('tie_') for t in spec['tables']), name


def test_no_query_skill_or_caveat_on_open_payments_is_left():
    queries.load_parts()
    assert not set(REMOVED_QUERIES) & set(queries.REGISTRY)
    for name, spec in queries.REGISTRY.items():
        assert not any(t.startswith('pay_') or t == 'ownership' for t in spec['tables']), name
        assert 'PAYMENTS' not in spec['caveats'] and 'industry-payments' not in spec['skills'], name
    assert not set(REMOVED_QUERIES) & {q for names in queries.ALSO.values() for q in names}
    assert 'industry-payments' not in queries.TOPICS


def test_parameters_are_validated_before_any_sql_runs(con):
    bad = [('ties_by_year', {'scope': 'community', 'id': '9'}, 'No community with id 9'),
           ('ties_by_year', {'scope': 'region', 'id': '1'}, 'scope must be one of'),
           ('ties_by_year', {'scope': 'community'}, 'needs the parameter id'),
           ('ties_by_year', {'scope': 'hcp', 'id': A, 'sql': 'drop table dim_hcp'}, 'Unknown parameter sql'),
           ('ties_by_manufacturer', {'scope': 'center', 'id': '000000'}, 'No center with id'),
           ('hcp_ties_papers', {}, 'needs the parameter npi'),
           ('hcp_ties_papers', {'npi': A, 'n': 500}, 'between 1 and 50'),
           ('hcp_ties_papers', {'npi': A, 'n': 'many'}, 'whole number'),
           ('product_facts', {'brand': 'Aspirin'}, 'brand must be one of'),
           ('product_events', {'lymphoma_only': 'maybe'}, 'lymphoma_only must be one of'),
           *((name, {'scope': 'community', 'id': '1'}, 'no query named') for name in REMOVED_QUERIES)]
    for name, params, message in bad:
        with pytest.raises(QueryError, match=message):
            queries.run(name, params, con=con)
    assert queries.run('product_events', {'lymphoma_only': ''}, con=con)['params']['lymphoma_only'] == 'no'
    assert queries.run('hcp_ties_papers', {'npi': A, 'n': '5'}, con=con)['params']['n'] == 5
    assert queries.run('ties_by_year', {'scope': 'community', 'id': '1'}, con=con, skill='disclosed-ties')['scope_label'].startswith('North orbit')
    with pytest.raises(QueryError, match='not part of the skill'):
        queries.run('product_events', {}, con=con, skill='disclosed-ties')
    assert con.execute('select count(*) from dim_hcp').fetchone()[0] == len(PEOPLE)


# ---------------------------------------------------------------- the real development pack, when it has been built

DEV = PACK / 'dev_money.sqlite'


@pytest.mark.skipif(not DEV.exists(), reason='agent/pack/dev_money.sqlite has not been built')
def test_every_query_runs_on_the_development_pack_and_it_holds_no_open_payments_table():
    con = sqlite3.connect(f'file:{DEV}?mode=ro', uri=True)
    one = lambda sql: con.execute(sql).fetchone()[0]
    assert {k: v for k, v in pack_money.check(con).items() if v} == {}
    assert pack.forbidden_tables(con) == []
    ids = {'community': '11', 'division_group': 'core',
           'center': one('select c.ccn from hcp_center c join tie_author_group g on g.npi = c.npi group by c.ccn order by count(*) desc limit 1'),
           'hcp': one('select g.npi from tie_author_group g join dim_hcp h on h.npi = g.npi where h.is_core = 1 group by g.npi order by count(*) desc limit 1')}
    for name in MONEY_QUERIES:
        spec = queries.REGISTRY.get(name) or queries.load_parts()[name]
        for scope, ident in ids.items() if 'scope' in spec['params'] else [(None, None)]:
            params = {'scope': scope, 'id': ident} if scope else {'npi': ids['hcp']} if 'npi' in spec['params'] else {}
            out = queries.run(name, params, con=con)
            assert out['row_count'] <= queries.MAX_ROWS and out['rows'], (name, scope)
    named = lambda **params: {r['manufacturer_group']: r['hcps_named'] for r in queries.run('ties_by_manufacturer', params, con=con)['rows']}
    core, everyone = named(scope='community_core', id='11'), named(scope='community', id='11')
    assert core and all(everyone[group] >= count for group, count in core.items())   # the core members are part of the community
    con.close()
