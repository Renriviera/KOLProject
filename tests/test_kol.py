"""Checks for the KOL community and composite-score harness."""
import shutil

import igraph as ig
import numpy as np
import pandas as pd
import pytest

from kolproject.common import ROOT
from kolproject.identity import HOLDOUT
from kolproject.kol.communities import (canonical, disconnected_communities, hub_role, leiden,
                                        participation_and_z)
from kolproject.kol.data import institution_label, load_cohort
from kolproject.kol.features import compute_features, shrunk_rate
from kolproject.kol.graph import CoauthorIncidence
from kolproject.kol.run import resolve, run, run_id
from kolproject.kol.scores import composite, percentile, renormalize


@pytest.fixture(scope='module')
def cohort():
    return load_cohort(ROOT)


@pytest.fixture(scope='module')
def incidence(cohort):
    return CoauthorIncidence(cohort)


def test_rebuilt_graph_matches_published_edges(cohort, incidence):
    edges = incidence.edges()
    index = {node: i for i, node in enumerate(cohort.nodes)}
    published = cohort.published_edges.assign(a=lambda d: d.hcp_id_a.map(index), b=lambda d: d.hcp_id_b.map(index))
    merged = edges.merge(published, on=['a', 'b'], how='outer', indicator=True, validate='one_to_one')
    assert (merged._merge == 'both').all()
    assert np.allclose(merged.fractional, merged.fractional_weight, rtol=0, atol=1e-12)
    assert (merged.shared == merged.shared_publications).all()


def test_features_reproduce_published_columns(cohort, incidence):
    graph = incidence.graph()
    features = compute_features(cohort, incidence, graph, leiden(graph, 1.0, 0))
    hcps = cohort.hcps
    assert np.allclose(features.pagerank, hcps.pagerank, atol=1e-10)
    assert np.allclose(features.betweenness, hcps.weighted_betweenness, atol=1e-12)
    assert np.allclose(features.strength, hcps.coauthor_fractional_strength, atol=1e-10)
    assert (features.publications == hcps.publications_2017_2025).all()
    assert (features.recent_publications == hcps.recent_publications_2023_2025).all()
    assert np.allclose(features.mean_citation_pct, hcps.mean_citation_year_percentile, atol=1e-12)


def test_guideline_holdout_label_never_enters_the_graph(cohort, incidence):
    assert cohort.labels.guideline_panel.sum() == 16
    assert HOLDOUT not in incidence.pmids
    assert not cohort.links.pmid.eq(HOLDOUT).any()


def test_leiden_is_seeded_canonical_and_connected(incidence):
    graph = incidence.graph()
    first, second = leiden(graph, 1.0, 7), leiden(graph, 1.0, 7)
    assert (first == second).all()
    sizes = np.bincount(first)[1:]
    assert (np.diff(sizes) <= 0).all()
    assert disconnected_communities(graph, first) == 0


def test_participation_and_roles_on_two_triangles():
    graph = ig.Graph(n=6, edges=[(0, 1), (1, 2), (0, 2), (3, 4), (4, 5), (3, 5), (2, 3)])
    graph.es['weight'] = [1.0] * 7
    participation, z = participation_and_z(graph, np.array([1, 1, 1, 2, 2, 2]))
    # Bridge node 2 has strength 3: two edges inside, one outside, so P = 1 - (2/3)^2 - (1/3)^2.
    assert participation[2] == pytest.approx(4 / 9)
    assert participation[0] == pytest.approx(0.0)
    assert z[0] == pytest.approx(0.0)
    assert hub_role(0.0, 0.0) == 'ultra-peripheral'
    assert hub_role(0.5, 3.0) == 'connector hub'
    assert (canonical([5, 5, 9, 9, 9]) == [2, 2, 1, 1, 1]).all()


def test_composite_contributions_sum_and_weights_are_checked():
    axes = pd.DataFrame({'a': [0.1, 0.5, 0.9], 'b': [0.9, 0.5, 0.1]}, index=['x', 'y', 'z'])
    scored = composite(axes, {'a': 0.75, 'b': 0.25})
    contributions = scored.filter(like='contrib_').sum(axis=1)
    assert np.allclose(contributions, scored.score)
    assert scored['rank'].to_dict() == {'z': 1, 'y': 2, 'x': 3}
    with pytest.raises(ValueError):
        composite(axes, {'a': 0.5, 'b': 0.6})
    with pytest.raises(ValueError):
        composite(axes, {'a': 1.2, 'b': -0.2})
    assert renormalize({'a': 0.5, 'b': 0.25, 'c': 0.25}, drop=['c']) == {'a': 2 / 3, 'b': 1 / 3}


def test_helpers_rank_missing_lowest_and_shrink_small_samples():
    assert percentile(pd.Series([np.nan, 1.0, 2.0])).tolist() == pytest.approx([1 / 6, 1 / 2, 5 / 6])
    rates = shrunk_rate(np.array([2.0, 20.0]), np.array([2.0, 40.0]), pseudo=4)
    assert rates[0] < 1.0 and rates[0] > rates[1] - 0.2
    assert institution_label('Lymphoma Service, Memorial Sloan Kettering Cancer Center, New York') == 'Memorial Sloan Kettering'
    assert institution_label('Division of Hematology, Some Regional Hospital, Ohio') == 'Some Regional Hospital'


def test_run_id_tracks_config_not_output_location():
    cfg = resolve({'seed': 1, 'quick': False, 'experiments': 'all', 'output_dir': 'a',
                   'community': {}, 'bootstrap': {}, 'perturbation': {}, 'face_validity': {},
                   'temporal': {}, 'node_removal': {}})
    moved = dict(cfg, output_dir='b')
    assert run_id(cfg, {'x': '1'}) == run_id(moved, {'x': '1'})
    assert run_id(cfg, {'x': '1'}) != run_id(dict(cfg, seed=2), {'x': '1'})


def test_quick_run_writes_scores_for_every_hcp(tmp_path):
    shutil.copytree(ROOT / 'Data' / 'processed', tmp_path / 'Data' / 'processed')
    import yaml
    cfg = yaml.safe_load((ROOT / 'configs' / 'kol.yaml').read_text())
    cfg.pop('hydra'), cfg.pop('defaults')
    cfg.update(quick=True, experiments=['leave_one_axis_out', 'interpretability', 'face_validity', 'temporal'])
    out = run(cfg, root=tmp_path)
    scores = pd.read_csv(out / 'kol_scores.csv', dtype={'hcp_id': str, 'npi': str})
    assert len(scores) == 500 and scores.hcp_id.is_unique
    for name in cfg['composites']:
        assert not scores.filter(like=f'{name}_contrib_industry').columns.size
        contributions = scores.filter(like=f'{name}_contrib_').sum(axis=1)
        assert np.allclose(contributions, scores[f'{name}_score'])
        assert sorted(scores[f'{name}_rank']) == list(range(1, 501))
    assert 'label_curated_seed' not in scores  # legacy pilot is local-only and absent here
    assert (out / 'report.md').read_text().count('## ') >= 4
    curves = pd.read_csv(out / 'roc_curves.csv')
    assert set(curves.label) == {'guideline_panel'}
    assert curves.groupby(['label', 'score']).tpr.max().eq(1.0).all()
    temporal = pd.read_csv(out / 'temporal_hcp.csv', dtype={'hcp_id': str})
    assert len(temporal) == 500 and 'new_coauthors_2023_2025' in temporal
    profiles = pd.read_csv(out / 'community_profiles.csv')
    assert profiles.label.notna().all() and profiles.tier.isin(
        ['firm', 'provisional', 'unstable', 'outside main network']).all()
    assert scores.community_tier.notna().all() and scores.community_label.notna().all()
    assert (out / 'bootstrap_communities.csv').exists() and (out / 'node_removal_leader.csv').exists()
    shares = pd.read_csv(out / 'membership_shares.csv', index_col='hcp_id')
    assert len(shares) == 500 and np.allclose(shares.sum(axis=1), 1.0)


def test_tiers_and_archetypes_follow_stated_thresholds():
    from kolproject.kol.labels import archetype, tier
    assert tier(30, 0.95, 0.9, 5)[0] == 'firm'
    assert tier(30, 0.95, 0.7, 5)[0] == 'provisional'
    assert tier(30, 0.70, 0.9, 5)[0] == 'unstable'
    assert tier(30, 0.95, 0.4, 5)[0] == 'unstable'
    assert tier(2, 1.0, 1.0, 5)[0] == 'outside main network'
    assert tier(30, 0.95, float('nan'), 5)[0] == 'firm'
    assert archetype(30, 0.7, 5) == 'single-institution orbit'
    assert archetype(30, 0.45, 5) == 'anchored network'
    assert archetype(30, 0.2, 5) == 'multi-institution network'


def test_title_themes_use_other_communities_as_background():
    from kolproject.kol.labels import TitleThemes
    titles = pd.Series({f'p{i}': t for i, t in enumerate(
        ['CD30 CAR T in Hodgkin lymphoma'] * 40 + ['Axicabtagene ciloleucel outcomes'] * 40
        + ['Neurotoxicity after CAR T'] * 40 + ['Axicabtagene ciloleucel in Hodgkin'] * 5)})
    community_one = [f'p{i}' for i in range(40)] + [f'p{i}' for i in range(120, 125)]
    themes = TitleThemes(titles, {1: community_one, 2: [f'p{i}' for i in range(40, 120)]},
                         prior_strength=10, min_df=2)
    assert {'cd30', 'hodgkin'} & set(' '.join(themes.themes(1)).split())
    assert themes.product_lean(2, min_papers=3)[0].startswith('axi-cel')
    assert themes.product_lean(1) == []


def test_no_industry_payment_data_enters_the_model(cohort, incidence):
    """Open Payments data was removed on 2026-12-13: no table, column, feature, axis or label may bring it back."""
    import yaml
    banned = ('payment', 'consulting', 'manufacturer', 'industry', 'advisor')  # patient_copay_usd is an always-blank column
    snapshot = ROOT / 'Data' / 'processed' / '2026-10-09'
    assert not (snapshot / 'general_payments_2024.csv').exists()
    assert not (snapshot / 'payment_query_status.csv').exists()
    assert not [c for c in cohort.hcps.columns if any(word in c.lower() for word in banned)]
    assert not hasattr(cohort, 'payments') and list(cohort.labels.columns)[0] == 'guideline_panel'
    assert not [c for c in cohort.labels.columns if any(word in c.lower() for word in banned)]
    assert not [path for path in cohort.input_hashes if 'payment' in path.lower()]
    graph = incidence.graph()
    features = compute_features(cohort, incidence, graph, leiden(graph, 1.0, 0))
    assert not [c for c in features.columns if any(word in c.lower() for word in banned)]
    cfg = yaml.safe_load((ROOT / 'configs' / 'kol.yaml').read_text())
    assert set(cfg['axes']) == {'prestige', 'bridging', 'impact', 'leadership', 'momentum'}
    assert all(set(weights) <= set(cfg['axes']) for weights in cfg['composites'].values())


def test_relative_weights_are_scaled_to_one_before_a_run():
    cfg = resolve({'seed': 1, 'quick': False, 'experiments': 'all', 'output_dir': 'a',
                   'composites': {'one': {'prestige': 0.35, 'bridging': 0.05, 'impact': 0.25,
                                          'leadership': 0.20, 'momentum': 0.05}}})
    weights = cfg['composites']['one']
    assert abs(sum(weights.values()) - 1) < 1e-12
    assert np.isclose(weights['prestige'], 0.35 / 0.90) and np.isclose(weights['impact'] / weights['leadership'], 1.25)
