"""Disclosed ties on papers: CAR-T manufacturers named in conflict-of-interest statements of CAR-T lymphoma papers.

One source. PubMed records of the 3,363 held CAR-T lymphoma papers (2026-10-09) and of the 699 papers of
`new_publications.csv` (2026-11-20) are fetched with NCBI E-utilities efetch in batches of 200 and frozen under
`Data/raw/2026-11-20/industry/`; conflict-of-interest statement text stays local, only derived flags are tracked.
Authors are the 500 core HCPs on held papers, and the linked NPIs of the 17,510-NPI universe on held and 2026 papers.

No Open Payments data is read. The nine tables of this module that held or summarised CMS Open Payments records were
removed from the snapshot on 2026-12-13, with the code that built and checked them. The six tables that remain are
the ones built from PubMed alone, and they are unchanged byte for byte.
"""
from __future__ import annotations

import csv
import hashlib
import io
import re
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

from .base import OUT, PROCESSED, SNAPSHOT, column, fetch, new_rows, now, publish, read_csv, request_log, write_module_metadata

MODULE = 'industry'
TABLES = ['publication_industry_disclosures', 'core_author_publication_industry_ties', 'core_hcp_disclosed_ties_by_year',
          'new_publication_industry_disclosures', 'universe_author_publication_industry_ties', 'core_hcp_new_paper_ties']
PAPERS, AUTHORS, TIES_BY_YEAR, NEW_PAPERS, UNIVERSE_AUTHORS, CORE_NEW = TABLES
# Tables of the publications module of this snapshot, read only.
NEW_PUBLICATIONS, NEW_AUTHORSHIPS, UNIVERSE_AUTHORSHIPS = 'new_publications', 'new_authorships', 'universe_authorships'
REMOVED = ('The tables of this module that held or summarised CMS Open Payments records were removed from the snapshot '
           'on 2026-12-13. The module reads PubMed only.')

EFETCH = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&retmode=xml&id='
BATCH = 200

# CAR-T manufacturer groups, matched case-insensitively in conflict-of-interest statements and author affiliations.
CART_MANUFACTURERS = {
    'Kite/Gilead': r'\bkite\b|\bgilead\b',
    'Bristol Myers Squibb/Celgene/Juno': r'bristol[- ]?myers|\bsquibb\b|\bbms\b|\bcelgene\b|\bjuno\b',
    'Novartis': r'\bnovartis\b',
    'Janssen/Johnson & Johnson': r'\bjans+en\b|johnson\s*(?:&|and)\s*johnson|\bj\s?&\s?j\b',
    'Legend Biotech': r'\blegend biotech\b|(?-i:\bLegend\b)',
    'Autolus': r'\bautolus\b',
    'bluebird bio/2seventy bio': r'\bbluebird\b|\b2seventy\b',
}
MANUFACTURER_PATTERNS = {group: re.compile(p, re.I) for group, p in CART_MANUFACTURERS.items()}
NO_CONFLICT = re.compile(r'\b(?:no|none|nothing)\b[^.]{0,60}\b(?:conflicts?|competing|disclos|financial)', re.I)


def manufacturers_named(text):
    """CAR-T manufacturer groups named in a text, in list order."""
    return [group for group, pattern in MANUFACTURER_PATTERNS.items() if text and pattern.search(text)]


def fingerprint(rows, key):
    """sha256 over every cell of a table read with read_csv, rows taken in key order."""
    digest = hashlib.sha256()
    for row in sorted(rows, key=lambda r: tuple(r[k] for k in key)):
        digest.update('\x1f'.join(f'{name}={value}' for name, value in row.items()).encode('utf-8') + b'\n')
    return digest.hexdigest()


# ---------------------------------------------------------------- PubMed

def held_pmids(processed=PROCESSED):
    return sorted({r['pmid'] for r in read_csv(processed / '2026-10-09' / 'publications.csv')}, key=int)


def fetch_pubmed(pmids):
    """Frozen efetch batches of the held PMIDs: (path, record) per batch, at most two requests a second."""
    return [fetch(EFETCH + ','.join(pmids[i:i + BATCH]), MODULE, pause=0.5, suffix='.xml')
            for i in range(0, len(pmids), BATCH)]


def text_of(node):
    return re.sub(r'\s+', ' ', ''.join(node.itertext())).strip() if node is not None else ''


def parse_articles(xml_bytes):
    """pmid -> {'coi', 'authors': [{last, fore, initials, affiliations}], 'revised', 'kind'} from one efetch payload.

    Journal articles (PubmedArticle) and books or book chapters (PubmedBookArticle, for example health technology
    assessment reports) are both read; a book record has its author list under BookDocument.
    """
    out = {}
    tree = ET.fromstring(xml_bytes)
    for tag, base, kind in [('PubmedArticle', 'MedlineCitation', 'journal_article'), ('PubmedBookArticle', 'BookDocument', 'book')]:
        for article in tree.iter(tag):
            pmid = text_of(article.find(f'{base}/PMID'))
            path = 'MedlineCitation/Article/AuthorList/Author' if kind == 'journal_article' else 'BookDocument/AuthorList/Author'
            authors = [{'last': text_of(a.find('LastName')), 'fore': text_of(a.find('ForeName')),
                        'initials': text_of(a.find('Initials')), 'collective': text_of(a.find('CollectiveName')),
                        'affiliations': [text_of(x) for x in a.findall('AffiliationInfo/Affiliation')]}
                       for a in article.findall(path)]
            revised = article.find(f'{base}/DateRevised')
            stamp = '-'.join(text_of(revised.find(k)) for k in ['Year', 'Month', 'Day']) if revised is not None else ''
            out[pmid] = {'coi': ' '.join(text_of(c) for c in article.iter('CoiStatement')).strip(), 'authors': authors,
                         'revised': stamp, 'kind': kind}
    return out


# Surnames that are also words of manufacturer names, never matched alone.
SURNAME_STOP = {'myers', 'squibb', 'bristol', 'johnson', 'kite', 'legend', 'juno', 'gilead', 'janssen', 'novartis'}


def author_patterns(author):
    """Regular expressions that find one author in a statement.

    Forms: full fore name and surname (periods optional), first fore name and surname, an honorific and surname
    (Dr. Surname), first initial and surname (B. Hill), the surname alone (case-sensitive, at least three letters,
    not a manufacturer word; also the last word of a compound surname), initials and surname, and initials alone with the surname initial (A.B.C., ABC, A.-B.C.).
    """
    last, fore, initials = author['last'], author['fore'], author['initials']
    if not last:
        return []
    surname = re.escape(last)
    found = [re.compile(r'\b(?:dr|drs|prof|professor)\.?\s+' + surname + r'\b', re.I)]
    words = [w for w in re.split(r'[\s.]+', fore) if w]
    if words:
        found.append(re.compile(r'\b' + r'\.?\s+'.join(re.escape(w) for w in words + [last]) + r'\b', re.I))
        found.append(re.compile(r'\b' + re.escape(words[0]) + r'\s+(?:[A-Z]\.?\s+)?' + surname + r'\b', re.I))
    if words:  # first initial, optional further initials or hyphen, then surname: 'B. Hill', 'M.-A. Perales'
        found.append(re.compile(r'(?<![A-Za-z])' + re.escape(words[0][0].upper()) + r'\.?(?:\s?-?[A-Z]\.?){0,2}\s?' + surname + r'\b'))
    if len(last) >= 3 and last.lower() not in SURNAME_STOP:  # surname alone, case-sensitive: 'Locke:', '(Epperla)'
        found.append(re.compile(r'(?<![A-Za-z\-])' + surname + r'\b'))
    tail = last.split()[-1]
    if ' ' in last and len(tail) >= 4 and tail.lower() not in SURNAME_STOP:  # last word of a compound surname
        found.append(re.compile(r'(?<![A-Za-z\-])' + re.escape(tail) + r'\b'))
    if initials:
        letters = list(initials) + [last[0].upper()]
        found.append(re.compile(r'(?<![A-Za-z.])' + r'\.?\s?-?'.join(letters) + r'\.?(?![A-Za-z])'))
        found.append(re.compile(r'\b' + r'\.?\s?'.join(initials) + r'\.?\s' + surname + r'\b'))
    return found


SENTENCE_END = re.compile(r'(?<=[a-z0-9)\]]{2})\.(?=\s|$)|\n')
# A sentence opening like these speaks for no single named author, or for an author tag the author list does not
# explain (initials then a colon or a reporting verb), so it ends the passage before it.
AUTHOR_TAG = re.compile(r'\s*(?:[A-Z][A-Z.\u00b7\-\s]{1,8}:|(?:[A-Z]\.\s?-?){1,4}\s|[A-Z][A-Za-z]?\.?\s?[A-Z]{1,3}\.?\s?:|[A-Z]{2,4}\s(?:reports?|has|have|is|received?|receives|serves?|declares?|holds?)\b|(?:dr|prof)\.?\s)')
GENERAL = re.compile(r'\s*(?:the\s+(?:remaining|other)|all\s+other|other\s+authors|none\s+of|no\s+other|the\s+authors?|'
                     r'this\s+(?:study|work|trial|research|article|manuscript)|funding|the\s+(?:study|trial|work)|'
                     r'author\s+contributions?|contributions?)\b', re.I)
JOINER = re.compile(r'^[\s,;&]*(?:and[\s,]*)?$', re.I)


def mentions(statement, authors):
    """(start, end, author index) of every author mention in a statement, earliest first, overlaps dropped."""
    found = sorted((m.start(), -m.end(), k) for k, a in enumerate(authors) for p in author_patterns(a)
                   for m in p.finditer(statement))
    out, reach = [], -1
    for start, end, k in found:
        if start >= reach:
            out.append((start, -end, k))
            reach = -end
    return out


def author_segments(statement, author, authors=None):
    """Passages of a statement that disclose for one author.

    A passage starts at a mention of the author and runs to the next mention of another author, to a sentence
    (ended by '.' after a lowercase word, a number or a bracket) that opens with general wording such as 'The
    remaining authors' or 'This study' or with an author tag (initials and a colon or a reporting verb, or 'Dr'), or to
    the end of the statement, whichever comes first. Another author
    mentioned right after this one with only commas, semicolons, '&' or 'and' between is co-named and does not end it.
    """
    authors = authors or [author]
    target = next((k for k, a in enumerate(authors) if a is author), None)
    if target is None and author in authors:
        target = authors.index(author)
    found = mentions(statement, authors)
    ends = [m.end() for m in SENTENCE_END.finditer(statement)
            if GENERAL.match(statement, m.end()) or AUTHOR_TAG.match(statement, m.end())] + [len(statement)]
    out = []
    for n, (start, end, k) in enumerate(found):
        if k != target:
            continue
        stop, last = next(e for e in ends if e >= end), end
        for other_start, other_end, other in found[n + 1:]:
            if other_start >= stop:
                break
            if other != target and not JOINER.match(statement[last:other_start]):
                stop = other_start
                break
            last = other_end
        out.append(statement[start:stop])
    return out


def author_tie(statement, authors, index):
    """(status, manufacturer groups) for author `index` of a paper under the statement parsing rule.

    no_statement: no statement. no_cart_manufacturer: the statement names no CAR-T manufacturer, so the author is not
    named with one. not_structured: a CAR-T manufacturer is named but no author of the paper can be found in the
    statement, so the statement cannot be read author by author. author_not_named: other authors are found, this
    one is not. author_named: the author is found; the groups are those named in the sentences that name the author.
    """
    if not statement:
        return 'no_statement', []
    if not manufacturers_named(statement):
        return 'no_cart_manufacturer', []
    if not mentions(statement, authors):
        return 'not_structured', []
    own = author_segments(statement, authors[index], authors) if index is not None else []
    if not own:
        return 'author_not_named', []
    return 'author_named', manufacturers_named(' '.join(own))


TIE_VALUE = {'no_statement': '', 'no_cart_manufacturer': '0', 'not_structured': '', 'author_not_named': '0'}


def locate(authors, position, last):
    """Index of a core author in the PubMed author list: by position and surname, else by a unique surname."""
    norm = lambda s: re.sub(r'[^a-z]', '', s.lower())
    i = int(position) - 1 if str(position).isdigit() else -1
    if 0 <= i < len(authors) and norm(authors[i]['last']) == norm(last):
        return i, 'position_and_surname'
    same = [k for k, a in enumerate(authors) if norm(a['last']) == norm(last)]
    return (same[0], 'unique_surname') if len(same) == 1 else (None, 'not_located')


# ---------------------------------------------------------------- record shaping

def paper_row(pmid, article, record):
    """One per-paper disclosure row from a parsed PubMed record (None when PubMed did not return the PMID)."""
    prov = {'source_id': record['source_id'], 'pubmed_url': f'https://pubmed.ncbi.nlm.nih.gov/{pmid}/',
            'pubmed_date_revised': article['revised'] if article else '', 'retrieved_at_utc': record['retrieved_at_utc']}
    if not article:
        blank = {k: '' for k in ['pubmed_author_count', 'coi_statement_present', 'coi_cart_manufacturers',
                                 'coi_cart_manufacturer_count', 'coi_no_conflict_wording', 'coi_names_authors',
                                 'industry_affiliation_authors', 'industry_coauthorship', 'industry_affiliation_groups',
                                 'coi_statement']}
        return {'pmid': pmid, 'pubmed_record_status': 'not_returned', 'pubmed_record_type': '', **blank, **prov,
                'pubmed_date_revised': 'not_returned'}
    coi, authors = article['coi'], article['authors']
    groups = manufacturers_named(coi)
    industry = [manufacturers_named(' | '.join(a['affiliations'])) for a in authors]
    return {'pmid': pmid, 'pubmed_record_status': 'returned', 'pubmed_record_type': article.get('kind', 'journal_article'),
            'pubmed_author_count': str(len(authors)),
            'coi_statement_present': str(int(bool(coi))), 'coi_cart_manufacturers': ';'.join(groups),
            'coi_cart_manufacturer_count': str(len(groups)) if coi else '',
            'coi_no_conflict_wording': str(int(bool(NO_CONFLICT.search(coi)))) if coi else '',
            'coi_names_authors': str(int(bool(mentions(coi, authors)))) if coi else '',
            'industry_affiliation_authors': str(sum(bool(g) for g in industry)),
            'industry_coauthorship': str(int(any(industry))),
            'industry_affiliation_groups': ';'.join(g for g in MANUFACTURER_PATTERNS if any(g in x for x in industry)),
            'coi_statement': coi, **prov, 'pubmed_date_revised': article['revised'] or 'not_reported'}


def author_row(link, article, record):
    """One (core NPI, PMID) row: is the author named in the statement, and named with a CAR-T manufacturer."""
    prov = {'source_id': record['source_id'], 'retrieved_at_utc': record['retrieved_at_utc'],
            'pubmed_date_revised': (article['revised'] or 'not_reported') if article else 'not_returned'}
    base = {'npi': link['npi'], 'pmid': link['pmid'], 'author_position': link['author_position']}
    if not article:
        return {**base, 'pubmed_author_located': 'record_not_returned', 'statement_status': '', 'named_in_statement': '',
                'named_with_cart_manufacturer': '', 'cart_manufacturers_named_for_author': '',
                'own_affiliation_cart_manufacturer': '', **prov}
    authors, coi = article['authors'], article['coi']
    index, how = locate(authors, link['author_position'], link['last_name_as_indexed'])
    status, groups = author_tie(coi, authors, index)
    named = ''
    if coi and mentions(coi, authors) and index is not None:
        named = str(int(bool(author_segments(coi, authors[index], authors))))
    tie = TIE_VALUE.get(status, str(int(bool(groups))))
    if status == 'author_named' and index is None:
        tie = ''
    own = '' if index is None else str(int(bool(manufacturers_named(' | '.join(authors[index]['affiliations'])))))
    return {**base, 'pubmed_author_located': how, 'statement_status': status, 'named_in_statement': named,
            'named_with_cart_manufacturer': tie if index is not None or status in TIE_VALUE else '',
            'cart_manufacturers_named_for_author': ';'.join(groups), 'own_affiliation_cart_manufacturer': own, **prov}


# ---------------------------------------------------------------- columns

NEVER = 'Never blank.'


def pm(name, description, missing=NEVER, restricted=False):
    return column(name, description, missing, 'pubmed', restricted)


GROUP_TEXT = ('one of seven CAR-T manufacturer groups (Kite/Gilead; Bristol Myers Squibb/Celgene/Juno; Novartis; '
              'Janssen/Johnson & Johnson; Legend Biotech; Autolus; bluebird bio/2seventy bio)')


def paper_columns():
    na = 'Blank when PubMed did not return the record.'
    nos = 'Blank when PubMed did not return the record or it has no statement.'
    return [
        pm('pmid', 'PubMed identifier (PMID) of a held CAR-T lymphoma paper of publications.csv (2026-10-09); unique.'),
        pm('pubmed_record_status', 'returned when the efetch response held the PMID, not_returned otherwise.'),
        pm('pubmed_record_type', 'journal_article (PubmedArticle) or book (PubmedBookArticle, such as a health technology assessment report).', na),
        pm('pubmed_author_count', 'Number of entries in the PubMed author list (collective names included).', na),
        pm('coi_statement_present', '1 when the PubMed record carries a conflict-of-interest (COI) statement, else 0.', na),
        pm('coi_cart_manufacturers', f'CAR-T manufacturer groups named anywhere in the statement: {GROUP_TEXT[4:]}.', 'Blank when none is named or there is no statement.'),
        pm('coi_cart_manufacturer_count', 'Number of CAR-T manufacturer groups named in the statement.', nos),
        pm('coi_no_conflict_wording', '1 when the statement contains no-conflict wording (for example "no competing interests"), else 0; a statement can hold both.', nos),
        pm('coi_names_authors', '1 when at least one author of the paper is found in the statement by full name, initials and surname, or initials, else 0.', nos),
        pm('industry_affiliation_authors', 'Authors with at least one PubMed affiliation naming a CAR-T manufacturer group.', na),
        pm('industry_coauthorship', '1 when any author affiliation names a CAR-T manufacturer group, else 0.', na),
        pm('industry_affiliation_groups', 'CAR-T manufacturer groups named in author affiliations.', 'Blank when none or the record was not returned.'),
        pm('coi_statement', 'Conflict-of-interest statement text as published; publisher text, kept local.', 'Blank when none.', restricted=True),
        pm('source_id', 'Identifier of the frozen efetch response (Data/raw/2026-11-20/industry/) holding the record.'),
        pm('pubmed_url', 'PubMed page of the paper.'),
        pm('pubmed_date_revised', 'DateRevised of the PubMed record (YYYY-MM-DD), the version read; not_returned or not_reported otherwise.'),
        pm('retrieved_at_utc', 'Coordinated Universal Time (UTC) at which the efetch response was retrieved.')]


def author_columns():
    unk = 'Blank when the record was not returned, has no statement, or the author could not be read from it.'
    return [
        pm('npi', 'Ten-digit National Provider Identifier (NPI) of a core HCP (hcps.csv, 2026-10-09).'),
        pm('pmid', 'PubMed identifier of a held paper; (npi, pmid) is a link of authorships.csv (2026-10-09) and the key here.'),
        pm('author_position', 'Position of the core author in the author list, from authorships.csv.'),
        pm('pubmed_author_located', 'How the core author was found in the PubMed author list: position_and_surname, unique_surname, not_located or record_not_returned.'),
        pm('statement_status', 'no_statement; no_cart_manufacturer (statement names none); not_structured (names one but no author of the paper can be found in it); author_not_named; author_named.', 'Blank when the record was not returned.'),
        pm('named_in_statement', '1 when the author is found in a statement that names authors, else 0.', unk),
        pm('named_with_cart_manufacturer', '1 when a passage of the statement that discloses for this author names a CAR-T manufacturer group; 0 when it does not, when the statement names none, or when other authors are found and this one is not.', 'Blank when there is no statement, it is not structured, or the author was not located.'),
        pm('cart_manufacturers_named_for_author', 'CAR-T manufacturer groups named in the passages that disclose for this author.', 'Blank when none.'),
        pm('own_affiliation_cart_manufacturer', '1 when one of the author own PubMed affiliations names a CAR-T manufacturer group, else 0.', 'Blank when the author was not located or the record was not returned.'),
        pm('source_id', 'Identifier of the frozen efetch response holding the record.'),
        pm('pubmed_date_revised', 'DateRevised of the PubMed record (YYYY-MM-DD), the version read; not_returned or not_reported otherwise.'),
        pm('retrieved_at_utc', 'Coordinated Universal Time (UTC) at which the efetch response was retrieved.')]


def ties_by_year(links, years):
    """(core NPI, publication year) rows from the author-link table, for years with a held paper."""
    by_key = defaultdict(list)
    for r in links:
        by_key[r['npi'], years[r['pmid']]].append(r)
    out = []
    for (npi, year), rows in sorted(by_key.items()):
        row = {'npi': npi, 'publication_year': year, 'held_papers': str(len(rows)),
               'papers_with_coi_statement': str(sum(r['statement_status'] not in ('', 'no_statement') for r in rows)),
               'papers_determinable': str(sum(r['named_with_cart_manufacturer'] != '' for r in rows)),
               'papers_named_with_cart_manufacturer': str(sum(r['named_with_cart_manufacturer'] == '1' for r in rows))}
        for group, label in GROUP_COLUMNS.items():
            row[f'papers_named_with_{label}'] = str(sum(group in r['cart_manufacturers_named_for_author'].split(';') for r in rows))
        row.update({'inputs': f'{SNAPSHOT}/{AUTHORS};2026-10-09/publications', 'source_release_date': f'PubMed as retrieved {SNAPSHOT}',
                    'retrieved_at_utc': max(r['retrieved_at_utc'] for r in rows)})
        out.append(row)
    return out


GROUP_COLUMNS = {'Kite/Gilead': 'kite_gilead', 'Bristol Myers Squibb/Celgene/Juno': 'bms_celgene_juno', 'Novartis': 'novartis',
                 'Janssen/Johnson & Johnson': 'janssen_jnj', 'Legend Biotech': 'legend', 'Autolus': 'autolus',
                 'bluebird bio/2seventy bio': 'bluebird_2seventy'}


def ties_year_columns():
    pj = lambda n, d, m=NEVER: column(n, d, m, 'project')
    cols = [pj('npi', 'Ten-digit National Provider Identifier (NPI) of a core HCP (hcps.csv, 2026-10-09).'),
            pj('publication_year', 'Publication year of the held papers (publications.csv, 2026-10-09); only years in which the HCP has a held paper appear.'),
            pj('held_papers', 'Held CAR-T lymphoma papers of the HCP published in the year (authorships.csv links).'),
            pj('papers_with_coi_statement', 'Of those, papers whose PubMed record carries a conflict-of-interest statement.'),
            pj('papers_determinable', 'Papers whose statement lets the HCP tie be read (named_with_cart_manufacturer is 0 or 1).'),
            pj('papers_named_with_cart_manufacturer', 'Papers on which the statement discloses for the HCP a tie to a CAR-T manufacturer group.')]
    cols += [pj(f'papers_named_with_{label}', f'Papers on which the statement discloses for the HCP a tie to {group}.') for group, label in GROUP_COLUMNS.items()]
    return cols + [pj('inputs', 'Published tables the row is computed from, as snapshot/table.'),
                   pj('source_release_date', 'PubMed retrieval date of the statements.'),
                   pj('retrieved_at_utc', 'Latest UTC retrieval time of the efetch responses behind the row.')]


def core_new_rows(links, core):
    """One row per core HCP with a link to a paper first published in 2026 (new_authorships.csv)."""
    by_links = defaultdict(list)
    for r in links:
        if r['npi'] in core and r['link_table'] == NEW_AUTHORSHIPS:
            by_links[r['npi']].append(r)
    out = []
    for npi, rows in sorted(by_links.items()):
        disclosed = {g for r in rows for g in r['cart_manufacturers_named_for_author'].split(';') if g}
        count = lambda field, value: str(sum(r[field] == value for r in rows))
        out.append({'npi': npi, 'new_paper_links': str(len(rows)),
                    'new_paper_with_coi_statement': str(sum(r['statement_status'] not in ('', 'no_statement') for r in rows)),
                    'new_paper_named_with_cart_manufacturer': count('named_with_cart_manufacturer', '1'),
                    'new_paper_not_named_with_cart_manufacturer': count('named_with_cart_manufacturer', '0'),
                    'new_paper_undetermined': count('named_with_cart_manufacturer', ''),
                    'new_paper_disclosed_cart_manufacturer_groups': ';'.join(g for g in CART_MANUFACTURERS if g in disclosed),
                    'new_paper_own_cart_affiliation': count('own_affiliation_cart_manufacturer', '1'),
                    'inputs': f'{SNAPSHOT}/{UNIVERSE_AUTHORS}', 'source_release_date': f'PubMed as retrieved {SNAPSHOT}',
                    'retrieved_at_utc': max(r['retrieved_at_utc'] for r in rows)})
    return out


def universe_author_columns():
    return [c for c in author_columns() if c['column'] != 'npi' and c['column'] != 'pmid'][:0] + [
        pm('npi', 'Ten-digit National Provider Identifier (NPI) of a universe NPI (hcp_divisions.csv, 2026-10-24), core or not.'),
        pm('pmid', 'PubMed identifier; (npi, pmid) is a link of universe_authorships.csv or new_authorships.csv (2026-11-20) and the key here; no pair is also in core_author_publication_industry_ties.'),
        pm('link_table', 'Link table the pair comes from: universe_authorships (non-core NPI on a held paper) or new_authorships (core or non-core NPI on a paper first published in 2026).'),
        pm('is_core', '1 when the NPI is one of the 500 core HCPs (hcps.csv, 2026-10-09), else 0.'),
        *[c for c in author_columns() if c['column'] not in ('npi', 'pmid')]]


def new_paper_columns():
    cols = paper_columns()
    cols[0] = pm('pmid', 'PubMed identifier (PMID) of a CAR-T lymphoma paper first published in 2026 (new_publications.csv, 2026-11-20); unique, and never also in publication_industry_disclosures.')
    return cols


def core_new_columns():
    pj = lambda n, d, m=NEVER: column(n, d, m, 'project')
    return [pj('npi', 'Ten-digit NPI of a core HCP (hcps.csv, 2026-10-09) with at least one link to a 2026 paper in new_authorships.csv; core HCPs without one are absent.'),
            pj('new_paper_links', 'Links of the HCP to papers first published in 2026.'),
            pj('new_paper_with_coi_statement', 'Of those, papers whose PubMed record carries a conflict-of-interest statement.'),
            pj('new_paper_named_with_cart_manufacturer', 'Papers whose statement discloses for the HCP a tie to a CAR-T manufacturer group.'),
            pj('new_paper_not_named_with_cart_manufacturer', 'Papers whose statement is read as naming no CAR-T manufacturer group for the HCP.'),
            pj('new_paper_undetermined', 'Papers with no statement, an unreadable statement, or the HCP not located.'),
            pj('new_paper_disclosed_cart_manufacturer_groups', 'CAR-T manufacturer groups disclosed for the HCP on 2026 papers.', 'Blank when none.'),
            pj('new_paper_own_cart_affiliation', 'Papers on which one of the HCP own affiliations names a CAR-T manufacturer group.'),
            pj('inputs', 'Published table the row is computed from.'),
            pj('source_release_date', 'PubMed retrieval date of the statements.'),
            pj('retrieved_at_utc', 'Latest UTC retrieval time of the efetch responses behind the row.')]


COLUMNS = {PAPERS: paper_columns, AUTHORS: author_columns, TIES_BY_YEAR: ties_year_columns, NEW_PAPERS: new_paper_columns,
           UNIVERSE_AUTHORS: universe_author_columns, CORE_NEW: core_new_columns}
KEYS = {PAPERS: ['pmid'], AUTHORS: ['npi', 'pmid'], TIES_BY_YEAR: ['npi', 'publication_year'], NEW_PAPERS: ['pmid'],
        UNIVERSE_AUTHORS: ['npi', 'pmid'], CORE_NEW: ['npi']}
PROVENANCE = {PAPERS: ['source_id', 'pubmed_date_revised', 'retrieved_at_utc'],
              AUTHORS: ['source_id', 'pubmed_date_revised', 'retrieved_at_utc'],
              TIES_BY_YEAR: ['inputs', 'source_release_date', 'retrieved_at_utc'],
              NEW_PAPERS: ['source_id', 'pubmed_date_revised', 'retrieved_at_utc'],
              UNIVERSE_AUTHORS: ['source_id', 'pubmed_date_revised', 'retrieved_at_utc'],
              CORE_NEW: ['inputs', 'source_release_date', 'retrieved_at_utc']}


# ---------------------------------------------------------------- headline

def headline(t):
    """Headline numbers recomputed from the published rows (t maps table name to rows read with read_csv)."""
    papers, links, ties, new, universe_links, core_new = (t[name] for name in TABLES)
    returned = [r for r in papers if r['pubmed_record_status'] == 'returned']
    non_core = [r for r in universe_links if r['is_core'] == '0']
    return {
        'papers': len(papers), 'papers_returned': len(returned),
        'papers_book_records': sum(r['pubmed_record_type'] == 'book' for r in returned),
        'papers_with_coi_statement': sum(r['coi_statement_present'] == '1' for r in returned),
        'papers_naming_cart_manufacturer': sum(bool(r['coi_cart_manufacturers']) for r in returned),
        'papers_with_industry_coauthorship': sum(r['industry_coauthorship'] == '1' for r in returned),
        'core_author_links': len(links), 'core_author_links_named_with_cart_manufacturer': sum(r['named_with_cart_manufacturer'] == '1' for r in links),
        'core_author_links_not_named_with_cart_manufacturer': sum(r['named_with_cart_manufacturer'] == '0' for r in links),
        'core_author_links_undetermined': sum(r['named_with_cart_manufacturer'] == '' for r in links),
        'core_hcps_named_with_cart_manufacturer': len({r['npi'] for r in links if r['named_with_cart_manufacturer'] == '1'}),
        'core_author_links_with_own_cart_affiliation': sum(r['own_affiliation_cart_manufacturer'] == '1' for r in links),
        'new_papers': len(new), 'new_papers_returned': sum(r['pubmed_record_status'] == 'returned' for r in new),
        'new_papers_with_coi_statement': sum(r['coi_statement_present'] == '1' for r in new),
        'new_papers_without_coi_statement': sum(r['coi_statement_present'] == '0' for r in new),
        'new_papers_naming_cart_manufacturer': sum(bool(r['coi_cart_manufacturers']) for r in new),
        'new_papers_with_industry_coauthorship': sum(r['industry_coauthorship'] == '1' for r in new),
        'universe_links': len(universe_links), 'universe_links_new_papers': sum(r['link_table'] == NEW_AUTHORSHIPS for r in universe_links),
        'universe_links_named_with_cart_manufacturer': sum(r['named_with_cart_manufacturer'] == '1' for r in universe_links),
        'universe_links_undetermined': sum(r['named_with_cart_manufacturer'] == '' for r in universe_links),
        'non_core_npis_with_links': len({r['npi'] for r in non_core}),
        'non_core_npis_named_with_cart_manufacturer': len({r['npi'] for r in non_core if r['named_with_cart_manufacturer'] == '1'}),
        'core_hcps_with_new_papers': len(core_new),
        'core_hcps_named_on_new_papers': sum(r['new_paper_named_with_cart_manufacturer'] != '0' for r in core_new),
        'ties_by_year_rows': len(ties), 'ties_by_year_npis': len({r['npi'] for r in ties}),
        'ties_by_year_named_with_cart_manufacturer': sum(int(r['papers_named_with_cart_manufacturer']) for r in ties),
    }


def link_errors(paper, links):
    """Rule violations of author-link rows against their paper rows (paper maps PMID to row)."""
    bad = 0
    for r in links:
        p = paper[r['pmid']]
        status, tie = r['statement_status'], r['named_with_cart_manufacturer']
        bad += (p['pubmed_record_status'] != 'returned') != (status == '')
        bad += (status == 'no_statement') != (p.get('coi_statement_present') == '0' and p['pubmed_record_status'] == 'returned')
        bad += status == 'no_cart_manufacturer' and (tie != '0' or bool(p['coi_cart_manufacturers']))
        bad += status in ('no_statement', 'not_structured') and tie != ''
        bad += status == 'author_not_named' and (tie != '0' or r['named_in_statement'] != '0')
        bad += status == 'author_named' and (r['named_in_statement'] != '1' or tie != str(int(bool(r['cart_manufacturers_named_for_author']))))
        bad += bool(set(filter(None, r['cart_manufacturers_named_for_author'].split(';'))) - set(filter(None, p['coi_cart_manufacturers'].split(';'))))
    return bad


def paper_errors(papers):
    """Blank and count rules of paper rows."""
    bad, groups = 0, set(CART_MANUFACTURERS)
    for r in papers:
        returned, statement = r['pubmed_record_status'] == 'returned', r['coi_statement_present'] == '1'
        for field in ['coi_cart_manufacturer_count', 'coi_no_conflict_wording', 'coi_names_authors']:
            bad += (r[field] == '') == statement
        bad += (r['coi_statement_present'] == '') == returned
        bad += returned and ((r['industry_affiliation_authors'] != '0') != bool(r['industry_affiliation_groups']))
        named = list(filter(None, r['coi_cart_manufacturers'].split(';')))
        bad += statement and r['coi_cart_manufacturer_count'] != str(len(named))
        bad += bool(set(named) - groups) or bool(set(filter(None, r['industry_affiliation_groups'].split(';'))) - groups)
    return bad


def new_link_checks(data, name, core):
    """Checks of the tables built on the publications module's 2026 papers and universe links."""
    out = {}
    held, new = data[PAPERS], data[NEW_PAPERS]
    out[name('paper_tables_overlap')] = len({r['pmid'] for r in held} & {r['pmid'] for r in new})
    out[name('new_papers_not_new_publications')] = int({r['pmid'] for r in new} != {r['pmid'] for r in data[NEW_PUBLICATIONS]})
    out[name('new_paper_rules')] = paper_errors(new)
    links = data[UNIVERSE_AUTHORS]
    expected = {(r['npi'], r['pmid']): UNIVERSE_AUTHORSHIPS for r in data[UNIVERSE_AUTHORSHIPS]}
    expected.update({(r['npi'], r['pmid']): NEW_AUTHORSHIPS for r in data[NEW_AUTHORSHIPS]})
    out[name('author_tables_overlap')] = len({(r['npi'], r['pmid']) for r in links} & {(r['npi'], r['pmid']) for r in data[AUTHORS]})
    out[name('universe_links_not_link_tables')] = int({(r['npi'], r['pmid']): r['link_table'] for r in links} != expected)
    universe_npis = {r['npi'] for r in data['universe']}
    out[name('universe_links_npi_not_in_universe')] = sum(r['npi'] not in universe_npis for r in links)
    out[name('universe_links_is_core')] = sum(r['is_core'] != str(int(r['npi'] in core)) for r in links)
    out[name('universe_links_core_on_held_paper')] = sum(r['link_table'] == UNIVERSE_AUTHORSHIPS and r['npi'] in core for r in links)
    paper = {r['pmid']: r for r in held + new}
    out[name('universe_links_unknown_paper')] = sum(r['pmid'] not in paper for r in links)
    if not out[name('universe_links_unknown_paper')]:
        out[name('universe_link_rows_consistent')] = link_errors(paper, links)
    out[name('core_new_recompute')] = int(core_new_rows(links, core) != data[CORE_NEW])
    return out


# ---------------------------------------------------------------- build

def unchanged(table, rows):
    """True when the table is not yet written or its file equals, byte for byte, what publish would write."""
    path = OUT / f'{table}.csv'
    if not path.exists():
        return True
    public = [c['column'] for c in COLUMNS[table]() if not c['restricted']]
    buffer = io.StringIO(newline='')
    writer = csv.DictWriter(buffer, fieldnames=public)
    writer.writeheader()
    writer.writerows([{n: r[n] for n in public} for r in rows])
    return buffer.getvalue().encode('utf-8') == path.read_bytes()


def build():
    started = now()
    core = {r['npi'] for r in read_csv(PROCESSED / '2026-10-09' / 'hcps.csv')}
    candidates, dedup, tables = {}, {}, {}
    pmids = held_pmids()
    batches = fetch_pubmed(pmids)
    articles, where = {}, {}
    for path, record in batches:
        parsed = parse_articles(path.read_bytes())
        articles.update(parsed)
        where.update({pmid: record for pmid in parsed})
    fallback = {pmid: batches[i // BATCH][1] for i, pmid in enumerate(pmids)}
    tables[PAPERS] = [paper_row(pmid, articles.get(pmid), where.get(pmid, fallback[pmid])) for pmid in pmids]
    links = read_csv(PROCESSED / '2026-10-09' / 'authorships.csv')
    tables[AUTHORS] = [author_row(link, articles.get(link['pmid']), where.get(link['pmid'], fallback[link['pmid']]))
                       for link in sorted(links, key=lambda r: (r['npi'], int(r['pmid'])))]
    new_pmids = sorted({r['pmid'] for r in read_csv(OUT / f'{NEW_PUBLICATIONS}.csv')}, key=int)
    assert not set(new_pmids) & set(pmids), 'A new PMID is also a held PMID'
    new_batches = fetch_pubmed(new_pmids)
    for path, record in new_batches:
        parsed = parse_articles(path.read_bytes())
        articles.update(parsed)
        where.update({pmid: record for pmid in parsed})
    fallback.update({pmid: new_batches[i // BATCH][1] for i, pmid in enumerate(new_pmids)})
    tables[NEW_PAPERS] = [paper_row(pmid, articles.get(pmid), where.get(pmid, fallback[pmid])) for pmid in new_pmids]
    universe_links = [{**r, 'link_table': UNIVERSE_AUTHORSHIPS} for r in read_csv(OUT / f'{UNIVERSE_AUTHORSHIPS}.csv')]
    universe_links += [{**r, 'link_table': NEW_AUTHORSHIPS} for r in read_csv(OUT / f'{NEW_AUTHORSHIPS}.csv')]
    candidates[UNIVERSE_AUTHORS] = [{**author_row(link, articles.get(link['pmid']), where.get(link['pmid'], fallback[link['pmid']])),
                                     'link_table': link['link_table'], 'is_core': str(int(link['npi'] in core))}
                                    for link in sorted(universe_links, key=lambda r: (r['npi'], int(r['pmid'])))]
    within, internal = new_rows(candidates[UNIVERSE_AUTHORS], KEYS[AUTHORS], set())
    tables[UNIVERSE_AUTHORS], earlier = new_rows(within, KEYS[AUTHORS], {(r['npi'], r['pmid']) for r in tables[AUTHORS]})
    dedup[UNIVERSE_AUTHORS] = {'candidate_rows': len(candidates[UNIVERSE_AUTHORS]), 'dropped_already_published': earlier,
                               'dropped_internal_duplicates': internal}
    tables[CORE_NEW] = core_new_rows(tables[UNIVERSE_AUTHORS], core)
    years = {r['pmid']: r['publication_year'] for r in read_csv(PROCESSED / '2026-10-09' / 'publications.csv')}
    tables[TIES_BY_YEAR] = ties_by_year(tables[AUTHORS], years)
    for table in [PAPERS, AUTHORS, TIES_BY_YEAR, NEW_PAPERS, CORE_NEW]:
        kept, internal = new_rows(tables[table], KEYS[table], set())
        dedup[table] = {'candidate_rows': len(tables[table]), 'dropped_already_published': 0, 'dropped_internal_duplicates': internal}
        tables[table] = kept
    for t in TABLES:  # the published tables must not change by a byte
        assert unchanged(t, tables[t]), f'{t}: a rebuild would change a published table'
    summaries_out = [publish(t, tables[t], COLUMNS[t](), KEYS[t], PROVENANCE[t]) for t in TABLES]
    public = {t: read_csv(OUT / f'{t}.csv') for t in TABLES}
    head = headline(public)
    web = [r for r in request_log(MODULE) if r['method'] == 'GET']
    write_module_metadata(MODULE, {
        'tables': summaries_out, 'headline': head, 'dedup': dedup,
        'sources': [
            {'name': 'PubMed records of the 3,363 held PMIDs and the 699 PMIDs of new_publications.csv (NCBI E-utilities efetch, XML)', 'publisher': 'National Library of Medicine (NLM), NCBI',
             'url': EFETCH.split('?')[0], 'release_or_version': 'Live PubMed records; DateRevised per paper in the table',
             'retrieved_from_utc': min(r['retrieved_at_utc'] for r in web), 'retrieved_to_utc': max(r['retrieved_at_utc'] for r in web),
             'how_obtained': f'efetch GET in batches of {BATCH} PMIDs (17 held, 4 new) plus one re-request of PMIDs first missing, at most two requests a second, frozen by fetch().',
             'requests': len(web), 'terms_class': 'NLM PubMed data, free reuse; abstracts and statements may be publisher copyright (statement text kept local)'}],
        'cart_manufacturer_patterns': CART_MANUFACTURERS,
        'statement_parsing_rule': author_tie.__doc__.strip() + ' ' + author_segments.__doc__.strip(),
        'statement_parsing_precision': PRECISION, 'statement_parsing_recall': RECALL,
        'fingerprints': {t: fingerprint(public[t], KEYS[t]) for t in TABLES},
        'limitations': LIMITATIONS, 'defects_open': DEFECTS, 'removed_2026_12_13': REMOVED,
    })
    print(MODULE.upper(), 'BUILT', {t: s['rows'] for t, s in zip(TABLES, summaries_out)}, 'started', started, flush=True)
    return head


PRECISION = {
    'measure': ('Precision of named_with_cart_manufacturer = 1: share of positive (core NPI, PMID) rows whose passage, read by '
                'hand, is the author own disclosure and names a manufacturer of the listed groups.'),
    'final_rule': {'draw': 'random.seed(5), 30 of all positive rows under the second-pass rule', 'checked': 30, 'correct': 30,
                   'precision': 1.0},
    'changed_rows': {'draw': 'random.seed(31), 30 of the positive rows whose value or groups changed with the second-pass rule',
                     'checked': 30, 'correct': 29,
                     'error': 'a passage ran past a co-author tagged by the last word of a compound surname; fixed by matching that word, after which the row is correct',
                     'corrected_by_rule': 'two first-pass positives became 0, both first-pass errors (an initials collision, and a passage running into the next author)'},
    'new_rows': {'draw': 'random.seed(1121), 20 of the positive rows of universe_author_publication_industry_ties (held papers of non-core NPIs and 2026 papers)',
                 'checked': 20, 'correct': 20, 'precision': 1.0,
                 'note': 'The 2026 statements use the same initials-and-verb layouts; no new format failed.'},
    'first_pass_rounds': [
        {'rule': 'sentence-only passages', 'checked': 20, 'correct': 18},
        {'rule': 'sentence plus next-author cut', 'checked': 30, 'correct': 30},
        {'rule': 'next-author cut with general-wording stops', 'checked': 30, 'correct': 29},
        {'rule': 'first-pass final rule, random.seed(4242)', 'checked': 30, 'correct': 30}],
}
RECALL = {
    'measure': ('Share of author links with value 0 or blank and a statement present (pool of about 1,450-1,490) that, read by hand, '
                'really disclose a CAR-T manufacturer tie for that author.'),
    'random_samples': [
        {'rule': 'first-pass rule', 'draw': 'random.seed(20261120), 40 links', 'missed_ties': 0},
        {'rule': 'second-pass rule', 'draw': 'random.seed(77), 40 links', 'missed_ties': 1,
         'causes': {'initials_collision': 1, 'surname_only': 0, 'misspelling': 0, 'company_alias': 0, 'initials_format': 0}}],
    'targeted_scan': {'rule': 'first-pass rule', 'method': 'every pool link whose surname appears within 250 characters before a group name, plus every author passage holding Legend alone, Jansen or Jansssen; candidates read by hand',
                      'candidates': 38, 'by_cause': {'surname_only_or_single_initial': 35, 'company_alias_legend_alone': 3},
                      'after_second_pass_rule': {'candidates_left': 2, 'detail': 'one surname that sits inside a company name (not a tie of that author), one paper with two authors of the same surname'}},
    'estimate': 'About 1 missed tie in 40 links with value 0 or blank after the second pass (random sample), mostly from authors who share initials; before the fix, the targeted scan found about 2.5% of the pool.',
}
LIMITATIONS = [
    'PubMed carries a conflict-of-interest statement only where the publisher deposited one; a missing statement is not evidence of no ties.',
    'CAR-T manufacturer names are matched by pattern; Gilead and Novartis and Johnson & Johnson and Bristol Myers Squibb make many non-CAR-T products, so a match is a tie to the company, not to a CAR-T product.',
    'Author matching in statements uses full names, first name and surname, honorific and surname, initials with surname, and initials; authors sharing initials on one paper cannot be told apart, a surname alone or a misspelled name is not found, and value 0 can therefore hide a tie.',
    'Manufacturer group patterns match "Legend" (capitalised) and "Janssen" with any number of s, but not other misspellings such as "Jannsen", so groups named for an author are a floor.',
    'Authors sharing initials, or a surname, on one paper cannot be told apart; the earlier author in the PubMed list takes the mention (about 1 missed tie in 40 value-0 or blank links).',
    'core_hcp_disclosed_ties_by_year uses the publication year of publications.csv; a statement can describe ties of an earlier period than its year.',
]
DEFECTS = ['efetch returned no record for 9 held PMIDs (34700459-34700463, 34701125, 34701139, 34701146, 34701153: 2021 meeting abstracts indexed in Europe PMC); their rows are not_returned with blank flags.']


# ---------------------------------------------------------------- check

# Headline numbers of the published tables (PubMed as retrieved 2026-11-20).
HEADLINE = {
    'papers': 3363, 'papers_returned': 3354, 'papers_book_records': 37, 'papers_with_coi_statement': 1922,
    'papers_naming_cart_manufacturer': 783, 'papers_with_industry_coauthorship': 241, 'core_author_links': 4991,
    'core_author_links_named_with_cart_manufacturer': 1487,
    'core_author_links_not_named_with_cart_manufacturer': 1434, 'core_author_links_undetermined': 2070,
    'core_hcps_named_with_cart_manufacturer': 261, 'core_author_links_with_own_cart_affiliation': 25,
    'new_papers': 699, 'new_papers_returned': 699, 'new_papers_with_coi_statement': 471,
    'new_papers_without_coi_statement': 228, 'new_papers_naming_cart_manufacturer': 177,
    'new_papers_with_industry_coauthorship': 46, 'universe_links': 1993, 'universe_links_new_papers': 1138,
    'universe_links_named_with_cart_manufacturer': 432, 'universe_links_undetermined': 820,
    'non_core_npis_with_links': 618, 'non_core_npis_named_with_cart_manufacturer': 105,
    'core_hcps_with_new_papers': 292, 'core_hcps_named_on_new_papers': 131, 'ties_by_year_rows': 1996,
    'ties_by_year_npis': 500, 'ties_by_year_named_with_cart_manufacturer': 1487,
}


# sha256 of every cell of each published table (see fingerprint). After a rebuild on new inputs, replace with the
# 'fingerprints' object of the module metadata.
FINGERPRINTS = {
    'publication_industry_disclosures': '2c98147dd7bbdb0f7122c5949b7f23d411af05d8e094ec386b0d7f01595cbd33',
    'core_author_publication_industry_ties': 'e329152399f77d23e4118abb2996513094ee92b854ab04542c3746f4ef5a8612',
    'core_hcp_disclosed_ties_by_year': '859afd3fc81e54d033f2a6052763c81952b22a3db36119ea0878d5b81eeedaf7',
    'new_publication_industry_disclosures': '31f0a5a42501927085b03c7a380c8c1c9280bfcd0f485a9a8c5858bd58138ac8',
    'universe_author_publication_industry_ties': '273f7d4f87ff01323d2bcb94ce06e2ca69b17fd895c33fadb4483bcf581a8bc4',
    'core_hcp_new_paper_ties': 'b9c7bf2b335a250f4ef5c7c432e42e69a09270c4e92b752f0196cc2623319797',
}


def check(processed):
    """Error counts for the published tables, read only from a Data/processed directory; zero means pass."""
    name = lambda label: f'industry_{label}'
    here = processed / SNAPSHOT
    needed = {t: here / f'{t}.csv' for t in TABLES}
    needed.update({'universe': processed / '2026-10-24' / 'hcp_divisions.csv', 'core': processed / '2026-10-09' / 'hcps.csv',
                   'publications': processed / '2026-10-09' / 'publications.csv',
                   'authorships': processed / '2026-10-09' / 'authorships.csv',
                   NEW_PUBLICATIONS: here / f'{NEW_PUBLICATIONS}.csv', NEW_AUTHORSHIPS: here / f'{NEW_AUTHORSHIPS}.csv',
                   UNIVERSE_AUTHORSHIPS: here / f'{UNIVERSE_AUTHORSHIPS}.csv'})
    out = {name('files_present'): sum(not path.is_file() for path in needed.values())}
    if out[name('files_present')]:
        return out
    data = {key: read_csv(path) for key, path in needed.items()}
    papers, links, ties = data[PAPERS], data[AUTHORS], data[TIES_BY_YEAR]
    core = {r['npi'] for r in data['core']}

    for t in TABLES:
        public = [c['column'] for c in COLUMNS[t]() if not c['restricted']]
        out[name(f'{t}_columns')] = int(list(data[t][0].keys()) != public) if data[t] else 1
        keys = [tuple(r[k] for k in KEYS[t]) for r in data[t]]
        out[name(f'{t}_duplicate_keys')] = len(keys) - len(set(keys))
        out[name(f'{t}_blank_keys')] = sum(not all(k) for k in keys)
        out[name(f'{t}_blank_provenance')] = sum(not r[c] for r in data[t] for c in PROVENANCE[t])

    # Joins.
    out[name('papers_not_held_set')] = int({r['pmid'] for r in papers} != {r['pmid'] for r in data['publications']})
    link_keys = {(r['npi'], r['pmid']) for r in data['authorships']}
    out[name('author_links_not_authorships')] = int({(r['npi'], r['pmid']) for r in links} != link_keys)
    out[name('author_npi_not_core')] = sum(r['npi'] not in core for r in links)

    # Value rules.
    groups = set(CART_MANUFACTURERS)
    out[name('paper_group_values')] = sum(bool(set(filter(None, r['coi_cart_manufacturers'].split(';'))) - groups) or
                                          bool(set(filter(None, r['industry_affiliation_groups'].split(';'))) - groups)
                                          for r in papers)
    out[name('paper_counts_consistent')] = sum(r['pubmed_record_status'] == 'returned' and r['coi_statement_present'] == '1'
                                               and r['coi_cart_manufacturer_count'] != str(len(list(filter(None, r['coi_cart_manufacturers'].split(';')))))
                                               for r in papers) + \
        sum(r['industry_coauthorship'] != ('' if r['pubmed_record_status'] != 'returned' else str(int(r['industry_affiliation_authors'] not in ('', '0'))))
            for r in papers)
    out[name('author_rows_consistent')] = link_errors({r['pmid']: r for r in papers}, links)

    # The yearly table equals its recomputation from the author links, and its rows sum to the links of each HCP.
    years = {r['pmid']: r['publication_year'] for r in data['publications']}
    out[name('ties_by_year_recompute')] = int(ties_by_year(links, years) != ties)
    fields = ['held_papers', 'papers_with_coi_statement', 'papers_determinable', 'papers_named_with_cart_manufacturer']
    totals, expected = defaultdict(Counter), defaultdict(Counter)
    for r in ties:
        for field in fields:
            totals[r['npi']][field] += int(r[field])
    for r in links:
        expected[r['npi']].update({'held_papers': 1, 'papers_with_coi_statement': int(r['statement_status'] not in ('', 'no_statement')),
                                   'papers_determinable': int(r['named_with_cart_manufacturer'] != ''),
                                   'papers_named_with_cart_manufacturer': int(r['named_with_cart_manufacturer'] == '1')})
    out[name('ties_by_year_sums_equal_author_links')] = sum(totals[npi][field] != expected[npi][field]
                                                             for npi in set(totals) | set(expected) for field in fields)

    out.update(new_link_checks(data, name, core))

    # Blank rules of the paper table, and affiliation groups agree with the author rows.
    bad = 0
    for r in papers:
        returned, statement = r['pubmed_record_status'] == 'returned', r['coi_statement_present'] == '1'
        for field in ['coi_cart_manufacturer_count', 'coi_no_conflict_wording', 'coi_names_authors']:
            bad += (r[field] == '') == statement
        bad += (r['coi_statement_present'] == '') == returned
        bad += returned and ((r['industry_affiliation_authors'] != '0') != bool(r['industry_affiliation_groups']))
    own_groups = defaultdict(int)
    for r in links:
        own_groups[r['pmid']] += r['own_affiliation_cart_manufacturer'] == '1'
    bad += sum(own_groups[r['pmid']] > int(r['industry_affiliation_authors'] or 0) for r in papers)
    out[name('paper_blank_rules')] = bad

    # sha256 over every cell of each table: values that cannot be recomputed from other published tables
    # (statement-derived flags) are pinned this way.
    for t in TABLES:
        out[name(f'{t}_fingerprint')] = int(fingerprint(data[t], KEYS[t]) != FINGERPRINTS.get(t))

    # Every headline total.
    recomputed = headline(data)
    for key, value in HEADLINE.items():
        out[name(f'headline_{key}')] = int(str(recomputed.get(key)) != str(value))
    out[name('headline_complete')] = len(set(recomputed) ^ set(HEADLINE))
    return out


if __name__ == '__main__':
    build()
