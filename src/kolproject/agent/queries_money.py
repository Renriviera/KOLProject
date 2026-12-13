"""Named queries on disclosed ties and the CAR-T products.

Every scoped query takes `scope` (one of `packbase.SCOPES`: an HCP, a community with or without its attached
HCPs, a center, a division group) and `id`, and reads the HCPs of the scope through `packbase.scope_filter`.

Disclosed ties come from conflict-of-interest statements on papers (PubMed). There are no queries on industry
payments, research payments or ownership interests: CMS Open Payments data is not in the pack.
"""
from __future__ import annotations

from .packbase import SCOPES, scope_filter
from .queries import BRANDS, QueryError, query

SCOPED = {'scope': 'scope', 'id': 'id'}
TIE_YEARS = '2017 to 2026'


def number(low, high, default):
    return {'type': 'integer', 'minimum': low, 'maximum': high, 'default': default}


def fetch(con, sql, args=()):
    """Rows of a read-only statement as dicts, whatever row factory the connection has."""
    cursor = con.execute(sql, args)
    names = [c[0] for c in cursor.description]
    return [dict(zip(names, row)) for row in cursor.fetchall()]


def members(scope):
    """SQL selecting the NPIs of a scope, with one `?` for the id."""
    try:
        return f'select h.npi from dim_hcp h where {scope_filter(scope)}'
    except ValueError:
        raise QueryError(f"scope must be one of: {', '.join(SCOPES)}.") from None


# ---------------------------------------------------------------- disclosed ties

@query('ties_by_year',
       'Conflict-of-interest disclosures on the papers of the HCPs of a scope, per publication year: papers, papers with a '
       'statement, papers where an HCP of the scope is named with a CAR-T manufacturer, and HCPs so named. The publication year is '
       'not the year of the relationship.',
       SCOPED,
       [('year', 'Publication year', 'year'), ('papers', 'Papers', 'count'), ('papers_with_statement', 'Papers with a statement', 'count'),
        ('papers_named', 'Papers naming an HCP with a CAR-T manufacturer', 'count'),
        ('hcps_named', 'HCPs named with a CAR-T manufacturer', 'count')],
       skills=['disclosed-ties'], default_panel={'type': 'line', 'x': 'year', 'y': ['papers_with_statement', 'papers_named']},
       caveats=['TIES', 'LABELS'], tables=['tie_author_paper'], years=TIE_YEARS)
def ties_by_year(con, scope, id):
    return fetch(con, f'''
        with recursive s as ({members(scope)}),
        t as (select a.npi, a.pmid, a.publication_year as year, a.named_with_cart_manufacturer as named,
                     a.statement_status is not null and a.statement_status != 'no_statement' as stated
              from tie_author_paper a join s on s.npi = a.npi),
        y(year) as (select min(year) from t union all select year + 1 from y where year < (select max(year) from t))
        select y.year, count(distinct t.pmid) as papers, count(distinct case when t.stated then t.pmid end) as papers_with_statement,
               count(distinct case when t.named = 1 then t.pmid end) as papers_named,
               count(distinct case when t.named = 1 then t.npi end) as hcps_named
        from y left join t on t.year = y.year where y.year is not null group by y.year order by y.year''', [id])


@query('ties_by_manufacturer',
       'CAR-T manufacturer groups named with the HCPs of a scope in conflict-of-interest statements: HCPs named, papers, and the '
       'first and last publication year. A tie is to the company, not to a CAR-T product.',
       SCOPED,
       [('manufacturer_group', 'Manufacturer group', 'text'), ('hcps_named', 'HCPs named with it', 'count'), ('papers', 'Papers', 'count'),
        ('first_year', 'First publication year', 'year'), ('last_year', 'Last publication year', 'year')],
       skills=['disclosed-ties'], default_panel={'type': 'bar', 'x': 'manufacturer_group', 'y': ['hcps_named', 'papers']},
       caveats=['TIES', 'LABELS'], tables=['tie_author_group', 'tie_author_paper'], years=TIE_YEARS)
def ties_by_manufacturer(con, scope, id):
    return fetch(con, f'''
        with s as ({members(scope)})
        select g.manufacturer_group, count(distinct g.npi) as hcps_named, count(distinct g.pmid) as papers,
               min(a.publication_year) as first_year, max(a.publication_year) as last_year
        from tie_author_group g join s on s.npi = g.npi join tie_author_paper a on a.npi = g.npi and a.pmid = g.pmid
        group by g.manufacturer_group order by hcps_named desc, papers desc, g.manufacturer_group''', [id])


def paper_columns(con):
    """(title, journal) expressions from the `pub` table when the people part has built it, else blanks."""
    columns = {r[1] for r in con.execute("pragma table_info('pub')")}
    if 'pmid' not in columns:
        return 'null', 'null', ''
    return ('p.title' if 'title' in columns else 'null', 'p.journal' if 'journal' in columns else 'null',
            'left join pub p on cast(p.pmid as text) = t.pmid')


@query('hcp_ties_papers',
       'Papers on which one HCP is named with a CAR-T manufacturer in the conflict-of-interest statement, newest first, with the '
       'manufacturer groups named. The statement text is never shown.',
       {'npi': 'npi', 'n': number(1, 50, 25)},
       [('pmid', 'PubMed id', 'id'), ('title', 'Title', 'text'), ('journal', 'Journal', 'text'), ('year', 'Publication year', 'year'),
        ('manufacturer_groups', 'Manufacturer groups named', 'text')],
       skills=['disclosed-ties', 'hcp-profile'], default_panel={'type': 'table'},
       caveats=['TIES'], tables=['tie_author_paper', 'pub'], years=TIE_YEARS)
def hcp_ties_papers(con, npi, n=25):
    if not con.execute('select 1 from dim_hcp where npi = ?', [npi]).fetchone():
        raise QueryError(f'No hcp with id {npi}. Call find_entity first.')
    title, journal, join = paper_columns(con)
    return fetch(con, f'''
        select t.pmid, {title} as title, {journal} as journal, t.year, t.manufacturer_groups
        from (select pmid, publication_year as year, replace(manufacturer_groups, ';', '; ') as manufacturer_groups
              from tie_author_paper where npi = ? and named_with_cart_manufacturer = 1
              order by publication_year desc, pmid desc limit ?) t {join}
        order by t.year desc, t.pmid desc''', [npi, n])


# ---------------------------------------------------------------- products

@query('product_facts',
       'The approved CAR-T products as the product table holds them: brand, generic and short name, company, partner, target, '
       'lymphoma product (1 yes, 0 no), Medicare billing code and first US approval date. One product when brand is given.',
       {'brand': {'type': 'string', 'enum': BRANDS, 'default': None}},
       [('brand', 'Brand', 'text'), ('generic', 'Generic name', 'text'), ('short_name', 'Short name', 'text'),
        ('company_group', 'Company', 'text'), ('partner', 'Partner', 'text'), ('target', 'Target', 'text'),
        ('lymphoma_product', 'Lymphoma product (1 yes, 0 no)', 'count'), ('hcpcs_code', 'Medicare billing code', 'text'),
        ('first_us_approval', 'First US approval', 'text')],
       skills=['product-timeline'], default_panel={'type': 'table'}, tables=['dim_product'], years='2017 to today')
def product_facts(con, brand=None):
    return fetch(con, '''
        select brand, generic, short_name, company_group, partner, target, lymphoma_product, hcpcs_code, first_us_approval
        from dim_product where ? is null or brand = ? order by first_us_approval, brand''', [brand, brand])


@query('product_events',
       'Dated approval, new-indication, coding and class-wide events, the vertical markers of time charts. With brand, only that '
       "product's events; lymphoma_only yes keeps lymphoma events. lymphoma and verified are flags (1 yes, 0 no); verified is 1 "
       'once the date was confirmed against its source.',
       {'brand': {'type': 'string', 'enum': BRANDS, 'default': None},
        'lymphoma_only': {'type': 'string', 'enum': ['yes', 'no'], 'default': 'no'}},
       [('date', 'Date', 'text'), ('label', 'Event', 'text'), ('brand', 'Brand', 'text'), ('event_type', 'Type', 'text'),
        ('lymphoma', 'Lymphoma event (1 yes, 0 no)', 'count'), ('verified', 'Date verified (1 yes, 0 no)', 'count')],
       skills=['product-timeline'], default_panel={'type': 'timeline', 'x': 'date', 'y': ['label'], 'split_by': 'brand'},
       tables=['product_event'], years='2017 to today')
def product_events(con, brand=None, lymphoma_only='no'):
    return fetch(con, '''
        select date, label, brand, event_type, lymphoma, verified
        from product_event where (? is null or brand = ?) and (? = 'no' or lymphoma = 1) order by date, label''',
                 [brand, brand, lymphoma_only])
