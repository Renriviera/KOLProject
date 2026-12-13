"""Disclosed-ties tables of the agent pack, and the CAR-T manufacturer groups.

Everything is read from published tables of the 2026-10-09 and 2026-11-20 snapshots that derive from PubMed.
Two rules shape the tables:

- Free text stays out: no conflict-of-interest statement text and no affiliation text, only flags and the CAR-T
  manufacturer groups a statement names.
- No CMS Open Payments data is loaded. General payments, research payments and ownership interests were removed
  from the pack on 2026-12-13 and must not come back: `pack.forbidden_tables` fails the build if they do.
"""
from __future__ import annotations

import sqlite3
from collections import Counter, defaultdict

from ..extensions.industry import CART_MANUFACTURERS, GROUP_COLUMNS
from .packbase import SNAPSHOTS, connect, create_table, read_rows, register, source
from .paths import PACK

TABLES = ['tie_paper', 'tie_author_paper', 'tie_author_group', 'tie_hcp_year', 'manufacturer']
SRC = {'papers_held': ('extensions', 'publication_industry_disclosures'),
       'papers_new': ('extensions', 'new_publication_industry_disclosures'),
       'authors_core': ('extensions', 'core_author_publication_industry_ties'),
       'authors_universe': ('extensions', 'universe_author_publication_industry_ties'),
       'ties_year': ('extensions', 'core_hcp_disclosed_ties_by_year'),
       'publications': ('cohort', 'publications'),
       'new_publications': ('extensions', 'new_publications')}
GROUPS = list(CART_MANUFACTURERS)
TIE_YEARS = '2017 to 2026'
# Column names that would mean free text or statement text reached the pack.
FREE_TEXT_COLUMNS = ('context', 'statement_text', 'coi_statement', 'terms', 'recipient_name', 'payee', 'third_party',
                     'products', 'product_categories', 'submitting', 'withheld', 'affiliation_text')

TIE_PAPER = [('pmid', 'text'), ('publication_year', 'int'), ('paper_set', 'text'), ('record_returned', 'int'), ('record_type', 'text'),
             ('statement_present', 'int'), ('manufacturer_groups', 'text'), ('manufacturer_group_count', 'int'),
             ('no_conflict_wording', 'int'), ('names_authors', 'int'), ('industry_affiliation_authors', 'int'),
             ('industry_coauthorship', 'int'), ('industry_affiliation_groups', 'text')]
TIE_AUTHOR = [('npi', 'text'), ('pmid', 'text'), ('publication_year', 'int'), ('paper_set', 'text'), ('is_core', 'int'),
              ('author_position', 'int'), ('author_located', 'text'), ('statement_status', 'text'), ('named_in_statement', 'int'),
              ('named_with_cart_manufacturer', 'int'), ('manufacturer_groups', 'text'), ('own_affiliation_cart_manufacturer', 'int')]
TIE_YEAR = [('npi', 'text'), ('year', 'int'), ('papers', 'int'), ('papers_with_statement', 'int'), ('papers_determinable', 'int'),
            ('papers_named_with_cart_manufacturer', 'int'), ('manufacturer_groups', 'text'), ('basis', 'text')]


def src(key):
    """Path of one published source table."""
    return source(*SRC[key])


def ref(key):
    """A source as 'snapshot/table', the form the manifest hashes."""
    return f'{SNAPSHOTS[SRC[key][0]]}/{SRC[key][1]}'


def number(text, kind=int):
    text = str(text if text is not None else '').strip()
    return kind(float(text)) if text else None


def ordered_groups(groups):
    return ';'.join(g for g in GROUPS if g in groups) or None


# ---------------------------------------------------------------- disclosed ties

def paper_years():
    years = {r['pmid']: int(r['publication_year']) for r in read_rows(src('publications'))}
    years.update({r['pmid']: int(r['publication_year']) for r in read_rows(src('new_publications'))})
    return years


def paper_rows(years):
    for key, paper_set in (('papers_held', 'held'), ('papers_new', 'new_2026')):
        for r in read_rows(src(key)):
            yield (r['pmid'], years.get(r['pmid']), paper_set, int(r['pubmed_record_status'] == 'returned'),
                   r['pubmed_record_type'] or None, number(r['coi_statement_present']), r['coi_cart_manufacturers'] or None,
                   number(r['coi_cart_manufacturer_count']), number(r['coi_no_conflict_wording']), number(r['coi_names_authors']),
                   number(r['industry_affiliation_authors']), number(r['industry_coauthorship']),
                   r['industry_affiliation_groups'] or None)


def author_rows(years):
    for key in ('authors_core', 'authors_universe'):
        for r in read_rows(src(key)):
            held = key == 'authors_core' or r['link_table'] == 'universe_authorships'
            yield (r['npi'], r['pmid'], years.get(r['pmid']), 'held' if held else 'new_2026',
                   1 if key == 'authors_core' else int(r['is_core']), number(r['author_position']), r['pubmed_author_located'] or None,
                   r['statement_status'] or None, number(r['named_in_statement']), number(r['named_with_cart_manufacturer']),
                   r['cart_manufacturers_named_for_author'] or None, number(r['own_affiliation_cart_manufacturer']))


def tie_years(links):
    """{(npi, year): [papers, with statement, determinable, named, groups]} with the published core table's rules."""
    out = {}
    for npi, _, year, _, _, _, _, status, _, named, groups, _ in links:
        cell = out.setdefault((npi, year), [0, 0, 0, 0, set()])
        cell[0] += 1
        cell[1] += status not in (None, 'no_statement')
        cell[2] += named is not None
        cell[3] += named == 1
        cell[4].update(g for g in (groups or '').split(';') if g)
    return out


def build_ties(con):
    years = paper_years()
    links = list(author_rows(years))
    create_table(con, 'tie_paper', TIE_PAPER, paper_rows(years), primary_key=['pmid'], indexes=['publication_year'])
    create_table(con, 'tie_author_paper', TIE_AUTHOR, links, primary_key=['npi', 'pmid'], indexes=['pmid', 'publication_year'])
    create_table(con, 'tie_author_group', [('npi', 'text'), ('pmid', 'text'), ('manufacturer_group', 'text')],
                 ((r[0], r[1], g) for r in links for g in (r[10] or '').split(';') if g),
                 primary_key=['npi', 'pmid', 'manufacturer_group'], indexes=['manufacturer_group', 'pmid'])
    published = [(r['npi'], int(r['publication_year']), int(r['held_papers']), int(r['papers_with_coi_statement']),
                  int(r['papers_determinable']), int(r['papers_named_with_cart_manufacturer']),
                  ordered_groups({g for g, label in GROUP_COLUMNS.items() if int(r[f'papers_named_with_{label}'])}),
                  'published_core_table') for r in read_rows(src('ties_year'))]
    derived = tie_years(r for r in links if not (r[4] == 1 and r[3] == 'held'))
    assert not {(r[0], r[1]) for r in published} & set(derived), 'A core HCP has a 2026-corpus paper in a year of the published table'
    rows = published + [(npi, year, *cell[:4], ordered_groups(cell[4]), 'derived_from_author_links')
                        for (npi, year), cell in sorted(derived.items())]
    create_table(con, 'tie_hcp_year', TIE_YEAR, rows, primary_key=['npi', 'year'], indexes=['year'])
    sources = [ref('authors_core'), ref('authors_universe'), ref('publications'), ref('new_publications')]
    register(con, 'tie_paper', 'paper', [ref('papers_held'), ref('papers_new'), ref('publications'), ref('new_publications')],
             'Per paper: whether PubMed carries a conflict-of-interest statement and which CAR-T manufacturer groups it '
             'names; flags only, never the statement text.', TIE_YEARS)
    register(con, 'tie_author_paper', 'HCP x paper', sources,
             'Per author link: whether the statement names the HCP with a CAR-T manufacturer group (1, 0, or blank when it '
             'cannot be read), and the groups named.', TIE_YEARS)
    register(con, 'tie_author_group', 'HCP x paper x manufacturer group', sources,
             'One row per CAR-T manufacturer group named for an HCP on a paper.', TIE_YEARS)
    register(con, 'tie_hcp_year', 'HCP x publication year', [ref('ties_year')] + sources,
             'Papers per HCP and publication year: with a statement, readable, and naming the HCP with a CAR-T manufacturer. '
             'Core HCPs on held papers come from the published table; non-core HCPs and 2026 papers are derived the same way.',
             TIE_YEARS)
    return len(links)


def build_manufacturers(con):
    """The manufacturer groups and their products, from the product table alone."""
    products = con.execute('select brand, company_group, partner from dim_product order by first_us_approval').fetchall()
    rows = [(group, ';'.join(b for b, g, _ in products if g == group) or None,
             ';'.join(b for b, _, p in products if p == group) or None) for group in GROUPS]
    create_table(con, 'manufacturer', [('manufacturer_group', 'text'), ('brands', 'text'), ('partner_brands', 'text')], rows,
                 primary_key=['manufacturer_group'])
    product_source = con.execute("select sources from pack_table where name = 'dim_product'").fetchone()
    register(con, 'manufacturer', 'CAR-T manufacturer group', [product_source[0]] if product_source else [],
             'The seven CAR-T manufacturer groups with their products, as owner and as partner.', '2017 to today')
    return len(rows)


def build(con):
    return {'tie_author_paper': build_ties(con), 'manufacturer': build_manufacturers(con)}


# ---------------------------------------------------------------- card facts

def span(first, last):
    return str(first) if first == last else f'{first} to {last}'


def plural(n, word):
    return f'{n:,} {word}' + ('' if n == 1 else 's')


def hcp_tie_facts(con, facts):
    groups = defaultdict(set)
    for npi, group in con.execute('select distinct npi, manufacturer_group from tie_author_group'):
        groups[npi].add(group)
    named_year = lambda pick: f'{pick}(case when named_with_cart_manufacturer = 1 then publication_year end)'
    for npi, papers, named, first, last in con.execute(f'''
            select npi, count(*), sum(named_with_cart_manufacturer = 1), {named_year('min')}, {named_year('max')}
            from tie_author_paper group by npi having sum(named_with_cart_manufacturer = 1) > 0'''):
        facts[('hcp', npi)].append(
            f'Named with a CAR-T manufacturer in the conflict-of-interest statement of {named:,} of {plural(papers, "linked paper")}, '
            f"published {span(first, last)}: {ordered_groups(groups[npi]).replace(';', ', ')}.")


def group_scope_facts(con, facts, kind, members, noun):
    """One sentence for each community or center with a disclosed tie; `members` is SQL giving (id, npi) pairs."""
    for ident, hcps in con.execute(f'''with s as ({members})
            select s.id, count(distinct a.npi) from s join tie_author_paper a on a.npi = s.npi
            where a.named_with_cart_manufacturer = 1 group by s.id order by s.id''').fetchall():
        facts[(kind, str(ident))].append(
            f'{plural(hcps, "HCP")} {noun} {"is" if hcps == 1 else "are"} named with a CAR-T manufacturer in a '
            "paper's conflict-of-interest statement, 2017 to 2026.")


def manufacturer_facts(con, facts):
    for group, hcps, papers in con.execute('select manufacturer_group, count(distinct npi), count(distinct pmid) '
                                           'from tie_author_group group by 1').fetchall():
        facts[('manufacturer', group)].append(
            f'Named with {plural(hcps, "HCP")} in conflict-of-interest statements on {plural(papers, "paper")}, 2017 to 2026.')


def card_facts(con):
    """Sentences on disclosed ties per HCP, community, center and manufacturer group."""
    facts = defaultdict(list)
    hcp_tie_facts(con, facts)
    named = "select community_id from dim_community where kind = 'named'"   # the isolated HCPs share one card: no totals for them
    group_scope_facts(con, facts, 'community', f'select community_id as id, npi from dim_hcp where community_id in ({named})',
                      'attached to this community')
    group_scope_facts(con, facts, 'center', 'select ccn as id, npi from hcp_center', 'linked to this center')
    manufacturer_facts(con, facts)
    return {key: sentences[:3] for key, sentences in facts.items()}


# ---------------------------------------------------------------- checks

def keyed(con, sql, width=2):
    """{first `width` columns: the other columns} for every row of a statement."""
    return {tuple(r[:width]): tuple(r[width:]) for r in con.execute(sql)}


def differences(found, expected):
    """Keys whose values differ between two dicts, plus keys in only one of them."""
    return sum(found.get(k) != expected.get(k) for k in set(found) | set(expected))


def check_tie_tables(con, one):
    """tie_paper, tie_author_paper and tie_author_group against their sources."""
    papers = list(read_rows(src('papers_held'))) + list(read_rows(src('papers_new')))
    authors = list(read_rows(src('authors_core'))) + list(read_rows(src('authors_universe')))
    groups_named = sum(len([g for g in r['cart_manufacturers_named_for_author'].split(';') if g]) for r in authors)
    return {'money_tie_paper_rows': abs(one('select count(*) from tie_paper') - len(papers)),
            'money_tie_paper_pmid_repeats': one('select count(*) - count(distinct pmid) from tie_paper'),
            'money_tie_paper_without_year': one('select count(*) from tie_paper where publication_year is null'),
            'money_tie_paper_statements': abs(one('select count(*) from tie_paper where statement_present = 1')
                                              - sum(r['coi_statement_present'] == '1' for r in papers)),
            'money_tie_author_rows': abs(one('select count(*) from tie_author_paper') - len(authors)),
            'money_tie_author_key_repeats': one("select count(*) - count(distinct npi || '|' || pmid) from tie_author_paper"),
            'money_tie_author_orphans': one('select count(*) from tie_author_paper where pmid not in (select pmid from tie_paper)'),
            'money_tie_author_core_flag': one('select count(*) from tie_author_paper a join dim_hcp h on h.npi = a.npi where h.is_core != a.is_core'),
            'money_tie_author_named': abs(one('select count(*) from tie_author_paper where named_with_cart_manufacturer = 1')
                                          - sum(r['named_with_cart_manufacturer'] == '1' for r in authors)),
            'money_tie_named_without_group': one('select count(*) from tie_author_paper where (named_with_cart_manufacturer = 1) '
                                                 '!= (manufacturer_groups is not null)'),
            'money_tie_group_rows': abs(one('select count(*) from tie_author_group') - groups_named),
            'money_tie_group_unknown': one('select count(*) from tie_author_group where manufacturer_group not in '
                                           '(select manufacturer_group from manufacturer)')}


def check_tie_years(con, one):
    """tie_hcp_year against the author links for everyone and against the published core table."""
    links = [tuple(r) for r in con.execute('select * from tie_author_paper')]
    again = {key: (*cell[:4], ordered_groups(cell[4])) for key, cell in tie_years(links).items()}
    table = {key: row[:5] for key, row in keyed(con, 'select * from tie_hcp_year').items()}
    by_group = keyed(con, '''
        select g.npi, a.publication_year, g.manufacturer_group, count(*) from tie_author_group g
        join tie_author_paper a on a.npi = g.npi and a.pmid = g.pmid where a.is_core = 1 and a.paper_set = 'held' group by 1, 2, 3''', 3)
    published = list(read_rows(src('ties_year')))

    def differs(r):
        key = (r['npi'], int(r['publication_year']))
        counts = tuple(int(r[c]) for c in ('held_papers', 'papers_with_coi_statement', 'papers_determinable', 'papers_named_with_cart_manufacturer'))
        return table.get(key, ())[:4] != counts or any(by_group.get((*key, group), (0,))[0] != int(r[f'papers_named_with_{label}'])
                                                       for group, label in GROUP_COLUMNS.items())
    out = {'money_tie_year_vs_links': differences(table, again),
           'money_tie_year_vs_core_table': (sum(differs(r) for r in published)
                                            + abs(one("select count(*) from tie_hcp_year where basis = 'published_core_table'") - len(published)))}
    return out


def check(con):
    """Zero means pass: counts equal the source tables, keys are unique, and the tables agree with each other."""
    one = lambda sql, *args: con.execute(sql, args).fetchone()[0]
    missing = sum(not one("select count(*) from sqlite_master where type = 'table' and name = ?", t) for t in TABLES)
    if missing:
        return {'money_missing_tables': missing}
    out = {'money_missing_tables': 0}
    for part in (check_tie_tables, check_tie_years):
        out.update(part(con, one))
    columns = [(t, r[1]) for t in TABLES for r in con.execute(f'pragma table_info("{t}")')]
    grouped = [t for t, c in columns if c == 'manufacturer_group' and t != 'manufacturer']
    out['money_unknown_npi'] = sum(one(f'select count(*) from "{t}" where npi not in (select npi from dim_hcp) or length(npi) != 10')
                                   for t, c in columns if c == 'npi')
    out['money_free_text_columns'] = sum(any(part in c.lower() for part in FREE_TEXT_COLUMNS) for _, c in columns)
    out['money_negative_values'] = sum(one(f'select count(*) from "{t}" where "{c}" < 0') for t, c in columns if c == 'papers')
    out['money_manufacturer_groups'] = (abs(one('select count(*) from manufacturer') - len(GROUPS)) + sum(
        one(f'select count(*) from "{t}" where manufacturer_group not in (select manufacturer_group from manufacturer)') for t in grouped))
    out['money_unregistered_tables'] = sum(not one('select count(*) from pack_table where name = ?', t) for t in TABLES)
    return out


def main():
    """Build the disclosed-ties tables into agent/pack/dev_money.sqlite, on a copy of the core tables, and check them."""
    path = PACK / 'dev_money.sqlite'
    for suffix in ('', '-wal', '-shm'):
        (PACK / f'dev_money.sqlite{suffix}').unlink(missing_ok=True)
    base = sqlite3.connect(f"file:{PACK / 'dims.sqlite'}?mode=ro", uri=True)
    con = connect(path)
    base.backup(con)
    base.close()
    summary = build(con)
    con.commit()
    rows = dict(con.execute('select name, rows from pack_table').fetchall())
    facts = card_facts(con)
    checks = check(con)
    print('TIES', summary)
    print('TABLES', {t: rows[t] for t in TABLES})
    print('CARD FACTS', dict(Counter(kind for kind, _ in facts)))
    print('CHECKS', len(checks), 'run; failing:', {k: v for k, v in checks.items() if v})
    con.close()


if __name__ == '__main__':
    main()
