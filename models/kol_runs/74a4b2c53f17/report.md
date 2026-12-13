# KOL community and composite-score experiments (run 74a4b2c53f17)

Scores describe academic visibility in a publication-selected cohort of 500 CAR-T lymphoma HCPs. They are not measures of prescribing influence, clinical quality, or referral volume.

- Inputs: 500 HCPs, 9378 coauthorship edges, 3320 included papers.
- Primary partition: Leiden (RB configuration), resolution 1.0, medoid of 50 seeds; 17 communities.
- Weak labels: guideline_panel (16 positives), curated_seed (44 positives).
- curated_seed: 48 manually curated seeds in the local legacy pilot, 44 present in the 500-HCP cohort.

## Composite definitions

Each axis is the mean cohort percentile of its features; each composite is 100 × the weighted sum of axes. Per-HCP contribution columns in `kol_scores.csv` sum to the score.

| axis | features | academic_authority | network_connector | rising_voice |
|---|---|---|---|---|
| prestige | pagerank | 0.39 | 0.22 | 0.17 |
| bridging | betweenness + participation | 0.06 | 0.44 | 0.11 |
| impact | mean_citation_pct | 0.28 | 0.11 | 0.17 |
| leadership | senior_rate | 0.22 | 0.11 | 0.11 |
| momentum | recent_share | 0.06 | 0.11 | 0.44 |

### Top 15: academic_authority

| display_name | institution | academic_authority_score | academic_authority_rank | academic_authority_bootstrap_rank_p2_5 | academic_authority_bootstrap_rank_p97_5 | academic_authority_weight_p_top25 | academic_authority_robustness_class |
|---|---|---|---|---|---|---|---|
| NARENDRANATH EPPERLA | Ohio State | 84.67 | 1 | 1.00 | 18.03 | 1.00 | robust leader |
| OLALEKAN OLANIYI OLUWOLE | Vanderbilt | 82.78 | 2 | 1.00 | 25.03 | 1.00 | robust leader |
| SATTVA S NEELAPU | MD Anderson | 82.69 | 3 | 1.00 | 26.00 | 1.00 | robust leader |
| ARMIN GHOBADI | WashU / Siteman | 82.36 | 4 | 1.00 | 45.05 | 1.00 | robust leader |
| CAMERON JOHN TURTLE | Fred Hutch / UW | 81.75 | 5 | 1.00 | 56.05 | 1.00 | robust leader |
| PETER RIEDELL | University of Chicago | 81.06 | 6 | 2.00 | 53.13 | 0.94 | robust leader |
| FREDERICK LUNDRY LOCKE | Moffitt | 80.77 | 7 | 1.98 | 26.03 | 0.96 | robust leader |
| NAUSHEEN AHMED | University of Kansas | 80.76 | 8 | 1.00 | 62.15 | 0.92 | robust leader |
| NIRAV N SHAH | Medical College of Wisconsin | 80.69 | 9 | 2.00 | 74.05 | 0.99 | robust leader |
| MIGUEL A PERALES | Memorial Sloan Kettering | 80.52 | 10 | 2.00 | 38.03 | 0.98 | robust leader |
| LEO GORDON | Northwestern / Lurie | 79.28 | 11 | 1.00 | 84.05 | 0.88 | weight-sensitive |
| MANALI K KAMDAR | University of Colorado | 79.14 | 12 | 2.00 | 68.03 | 0.91 | robust leader |
| REEM KARMALI | Northwestern / Lurie | 79.11 | 13 | 2.00 | 107.03 | 0.96 | robust leader |
| ALISON SEHGAL | UPMC Hillman Cancer Center | 79.10 | 14 | 1.00 | 102.05 | 0.85 | weight-sensitive |
| MICHAEL DAVID JAIN | Moffitt | 78.58 | 15 | 3.98 | 45.05 | 0.89 | weight-sensitive |

### Top 15: network_connector

| display_name | institution | network_connector_score | network_connector_rank | network_connector_bootstrap_rank_p2_5 | network_connector_bootstrap_rank_p97_5 | network_connector_weight_p_top25 | network_connector_robustness_class |
|---|---|---|---|---|---|---|---|
| NAUSHEEN AHMED | University of Kansas | 88.97 | 1 | 1.00 | 19.00 | 1.00 | robust leader |
| PETER RIEDELL | University of Chicago | 88.83 | 2 | 1.00 | 13.03 | 1.00 | robust leader |
| NARENDRANATH EPPERLA | Ohio State | 88.14 | 3 | 1.00 | 18.03 | 1.00 | robust leader |
| OLALEKAN OLANIYI OLUWOLE | Vanderbilt | 87.26 | 4 | 1.00 | 24.08 | 1.00 | robust leader |
| SAYED MEHDI HUSSAIN HAMADANI | Medical College of Wisconsin | 85.88 | 5 | 2.00 | 20.00 | 0.99 | robust leader |
| FREDERICK LUNDRY LOCKE | Moffitt | 84.63 | 6 | 4.00 | 30.03 | 0.96 | robust leader |
| VERONIKA BACHANOVA | University of Minnesota | 84.32 | 7 | 3.00 | 44.03 | 0.99 | robust leader |
| CARON ALYCE JACOBSON | Dana-Farber | 83.86 | 8 | 3.00 | 19.00 | 0.99 | robust leader |
| MAZYAR SHADMAN | Fred Hutch / UW | 83.79 | 9 | 3.00 | 34.08 | 0.99 | robust leader |
| MANALI K KAMDAR | University of Colorado | 83.70 | 10 | 2.00 | 38.00 | 0.99 | robust leader |
| NATALIE SOPHIA GROVER | UNC / Lineberger | 83.54 | 11 | 4.00 | 50.10 | 0.98 | robust leader |
| JAVIER LUIS MUNOZ | Mayo Clinic | 83.48 | 12 | 1.00 | 37.03 | 1.00 | robust leader |
| MIGUEL A PERALES | Memorial Sloan Kettering | 83.43 | 13 | 3.00 | 20.00 | 1.00 | robust leader |
| SATTVA S NEELAPU | MD Anderson | 83.06 | 14 | 4.00 | 31.03 | 0.93 | robust leader |
| LORETTA J NASTOUPIL | MD Anderson | 82.14 | 15 | 4.00 | 39.05 | 0.97 | robust leader |

### Top 15: rising_voice

| display_name | institution | rising_voice_score | rising_voice_rank | rising_voice_bootstrap_rank_p2_5 | rising_voice_bootstrap_rank_p97_5 | rising_voice_weight_p_top25 | rising_voice_robustness_class |
|---|---|---|---|---|---|---|---|
| NAUSHEEN AHMED | University of Kansas | 88.09 | 1 | 1.00 | 27.05 | 1.00 | robust leader |
| NARENDRANATH EPPERLA | Ohio State | 86.82 | 2 | 1.00 | 64.20 | 1.00 | robust leader |
| PETER RIEDELL | University of Chicago | 86.62 | 3 | 1.00 | 32.03 | 1.00 | robust leader |
| SAURABH DAHIYA | Stanford | 83.68 | 4 | 1.00 | 31.08 | 0.99 | robust leader |
| MANALI K KAMDAR | University of Colorado | 81.64 | 5 | 1.98 | 128.28 | 0.99 | robust leader |
| JAVIER LUIS MUNOZ | Mayo Clinic | 80.84 | 6 | 1.00 | 94.20 | 0.99 | robust leader |
| CRAIG SAUTER | Cleveland Clinic | 80.28 | 7 | 3.00 | 80.08 | 0.93 | robust leader |
| REEM KARMALI | Northwestern / Lurie | 79.86 | 8 | 1.98 | 157.18 | 0.97 | robust leader |
| AJAY MAJOR | University of Colorado | 79.64 | 9 | 2.98 | 260.93 | 0.90 | robust leader |
| MOHAMMAD ALHOMOUD | Memorial Sloan Kettering | 79.51 | 10 | 6.00 | 132.13 | 0.92 | robust leader |
| EVANDRO D BEZERRA | Ohio State | 78.29 | 11 | 5.98 | 141.13 | 0.94 | robust leader |
| LORI ANN LESLIE | Hackensack / Theurer | 78.11 | 12 | 5.00 | 164.10 | 0.89 | weight-sensitive |
| PRIYANKA A POPHALI | University of Wisconsin | 78.01 | 13 | 3.98 | 159.03 | 0.83 | weight-sensitive |
| TRENT PENG WANG | Miami / Sylvester | 77.96 | 14 | 4.95 | 270.55 | 0.82 | weight-sensitive |
| STEFAN KLAUS BARTA | Penn / Abramson | 77.30 | 15 | 4.98 | 162.25 | 0.73 | weight-sensitive |

## 1. Partition stability

_Seed and resolution stability of Leiden versus Louvain and the published greedy partition._

- **primary_resolution**: 1.0
- **primary_communities**: 17
- **leiden_seed_ami_mean**: 0.871
- **louvain_seed_ami_mean**: 0.792
- **greedy_ami_vs_leiden**: 0.778
- **seed_stable_communities**: 16
- **nodes_below_consensus_threshold**: 79
- runtime: 18.7s

| method | seeds | seed_to_seed_ami_mean | seed_to_seed_ami_min | ami_vs_leiden_medoid | modularity | communities | disconnected_communities |
|---|---|---|---|---|---|---|---|
| leiden (RB configuration) | 50 | 0.871 | 0.732 | 1.000 | 0.497 | 17.000 | 0 |
| louvain (igraph multilevel) | 50 | 0.792 | 0.635 | 0.803 | 0.491 | 16.000 | 0 |
| greedy modularity (published community_id) | 1 |  |  | 0.778 | 0.487 | 16.000 | 0 |

| resolution | communities_median | modularity_medoid | seed_ami_mean | seed_ami_min | largest | smallest_nontrivial | communities_ge_5 |
|---|---|---|---|---|---|---|---|
| 0.500 | 10.000 | 0.416 | 0.721 | 0.447 | 219 | 5 | 7 |
| 0.750 | 13.000 | 0.490 | 0.829 | 0.641 | 109 | 6 | 9 |
| 1.000 | 16.000 | 0.497 | 0.871 | 0.732 | 61 | 10 | 13 |
| 1.250 | 17.000 | 0.496 | 0.913 | 0.758 | 53 | 11 | 13 |
| 1.500 | 20.000 | 0.490 | 0.905 | 0.804 | 48 | 3 | 15 |
| 2.000 | 26.000 | 0.479 | 0.961 | 0.899 | 42 | 5 | 22 |

## 2. Edge-weighting ablation

_Recompute everything under four edge weightings and compare to the fractional primary._

- **robust_top50_academic_authority**: 38
- **robust_top50_network_connector**: 34
- **robust_top50_rising_voice**: 38
- **min_ami_vs_fractional**: 0.5
- **least_similar_weighting**: binary
- runtime: 1.1s

| weighting | definition | edges | communities | ami_vs_fractional | spearman_pagerank | spearman_betweenness | spearman_participation | spearman_strength | top50_overlap_academic_authority | top50_overlap_network_connector | top50_overlap_rising_voice |
|---|---|---|---|---|---|---|---|---|---|---|---|
| fractional | sum over shared papers of 1/(author_count - 1); the published weighting | 9378 | 17 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| binary | one per coauthor pair regardless of how many papers | 9378 | 11 | 0.500 | 0.850 | 0.663 | 0.799 | 0.846 | 0.820 | 0.820 | 0.860 |
| count | number of shared papers | 9378 | 15 | 0.558 | 0.935 | 0.797 | 0.743 | 0.928 | 0.920 | 0.800 | 0.900 |
| fractional_min2 | fractional weight, keeping only pairs with at least two shared papers | 3851 | 70 | 0.680 | 0.922 | 0.826 | 0.702 | 0.939 | 0.940 | 0.880 | 0.880 |

## 3. Bootstrap over papers

_Perturb the literature, rebuild graph, communities, features, and scores, and measure what survives._

- **replicates_per_perturbation**: 200
- **drop_fraction**: 0.1
- **resample_stable_communities**: 0
- **resample_dissolving_communities**: 4
- **drop10_stable_communities**: 8
- **drop10_dissolving_communities**: 1
- **academic_authority_median_ci_width_top25**: 54.1
- **network_connector_median_ci_width_top25**: 36.0
- **rising_voice_median_ci_width_top25**: 155.1
- runtime: 90.8s

| community | size | jaccard_resample_mean | jaccard_resample_p10 | verdict_resample | jaccard_drop10_mean | jaccard_drop10_p10 | verdict_drop10 |
|---|---|---|---|---|---|---|---|
| 1 | 61 | 0.439 | 0.276 | dissolves | 0.755 | 0.494 | stable |
| 2 | 56 | 0.499 | 0.338 | dissolves | 0.729 | 0.603 | pattern, not firm |
| 3 | 55 | 0.541 | 0.355 | weak | 0.711 | 0.486 | pattern, not firm |
| 4 | 53 | 0.697 | 0.525 | pattern, not firm | 0.893 | 0.836 | stable |
| 5 | 49 | 0.607 | 0.481 | pattern, not firm | 0.822 | 0.634 | stable |
| 6 | 44 | 0.745 | 0.629 | pattern, not firm | 0.911 | 0.823 | stable |
| 7 | 37 | 0.546 | 0.283 | weak | 0.736 | 0.354 | pattern, not firm |
| 8 | 32 | 0.563 | 0.329 | weak | 0.765 | 0.562 | stable |
| 9 | 30 | 0.698 | 0.519 | pattern, not firm | 0.818 | 0.674 | stable |
| 10 | 25 | 0.207 | 0.111 | dissolves | 0.290 | 0.143 | dissolves |
| 11 | 22 | 0.561 | 0.210 | weak | 0.897 | 0.840 | stable |
| 12 | 21 | 0.552 | 0.176 | weak | 0.798 | 0.277 | stable |
| 13 | 10 | 0.401 | 0.120 | dissolves | 0.677 | 0.159 | pattern, not firm |
| 14 | 2 | 0.912 | 0.500 | too small to assess | 0.998 | 1.000 | too small to assess |
| 15 | 1 | 1.000 | 1.000 | too small to assess | 1.000 | 1.000 | too small to assess |
| 16 | 1 | 1.000 | 1.000 | too small to assess | 1.000 | 1.000 | too small to assess |
| 17 | 1 | 1.000 | 1.000 | too small to assess | 1.000 | 1.000 | too small to assess |

| composite | median_ci_width_top25 | mean_p_top25_for_primary_top25 |
|---|---|---|
| academic_authority | 54.100 | 0.700 |
| network_connector | 36.025 | 0.754 |
| rising_voice | 155.050 | 0.538 |

## 4. Node-removal sensitivity

_Remove top PageRank nodes, globally and per community, and see which communities survive._

- **leader_dependent_communities**: 5
- **communities_tested**: 13
- **mean_jaccard_after_top10_removed**: 0.735
- runtime: 8.6s

| removed_top_pagerank | removed_names | mean_best_jaccard | communities_below_0_5 | ami_on_remaining |
|---|---|---|---|---|
| 1 | FREDERICK LUNDRY LOCKE | 0.921 | 0 | 0.932 |
| 3 | FREDERICK LUNDRY LOCKE; MIGUEL A PERALES; SAYED MEHDI HUSSAIN HAMADANI | 0.976 | 0 | 0.970 |
| 5 | FREDERICK LUNDRY LOCKE; MIGUEL A PERALES; SAYED MEHDI HUSSAIN HAMADANI; JULIO C CHAVEZ; CARON ALYCE JACOBSON | 0.926 | 0 | 0.950 |
| 10 | FREDERICK LUNDRY LOCKE; MIGUEL A PERALES; SAYED MEHDI HUSSAIN HAMADANI; JULIO C CHAVEZ; CARON ALYCE JACOBSON; OLALEKAN OLANIYI OLUWOLE; MOHAMED A KHARFAN DABAJA; SATTVA S NEELAPU; YI LIN; SAIRAH AHMED | 0.735 | 3 | 0.836 |
| 20 | FREDERICK LUNDRY LOCKE; MIGUEL A PERALES; SAYED MEHDI HUSSAIN HAMADANI; JULIO C CHAVEZ; CARON ALYCE JACOBSON; OLALEKAN OLANIYI OLUWOLE; MOHAMED A KHARFAN DABAJA; SATTVA S NEELAPU; YI LIN; SAIRAH AHMED; MICHAEL DAVID JAIN; LORETTA J NASTOUPIL; DAVID BERNARD MIKLOS; MAZYAR SHADMAN; ALEX HERRERA; MARIA LIA PALOMBA; STEPHEN J SCHUSTER; PETER RIEDELL; BRIAN THOMAS HILL; GUNJAN LALITCHANDRA SHAH | 0.764 | 1 | 0.823 |

| community | size | removed_leader | noise_floor_jaccard | jaccard_after_removal | drop_beyond_noise | pieces_holding_25pct | leader_dependent |
|---|---|---|---|---|---|---|---|
| 1 | 61 | OLALEKAN OLANIYI OLUWOLE | 0.968 | 0.574 | 0.394 | 1 | True |
| 2 | 56 | SAYED MEHDI HUSSAIN HAMADANI | 0.852 | 0.860 | -0.007 | 1 | False |
| 3 | 55 | NARENDRANATH EPPERLA | 0.846 | 0.365 | 0.481 | 2 | True |
| 4 | 53 | STEPHEN J SCHUSTER | 0.929 | 0.981 | -0.052 | 1 | False |
| 5 | 49 | CARON ALYCE JACOBSON | 0.796 | 0.896 | -0.100 | 1 | False |
| 6 | 44 | MIGUEL A PERALES | 0.956 | 0.955 | 0.001 | 1 | False |
| 7 | 37 | DAVID BERNARD MIKLOS | 0.974 | 1.000 | -0.026 | 1 | False |
| 8 | 32 | MAZYAR SHADMAN | 0.906 | 0.743 | 0.163 | 1 | True |
| 9 | 30 | SATTVA S NEELAPU | 0.933 | 0.700 | 0.233 | 1 | True |
| 10 | 25 | CRAIG SAUTER | 0.846 | 0.960 | -0.114 | 1 | False |
| 11 | 22 | FREDERICK LUNDRY LOCKE | 0.909 | 0.952 | -0.043 | 1 | False |
| 12 | 21 | ALEX HERRERA | 0.875 | 0.286 | 0.589 | 1 | True |
| 13 | 10 | NATALIE SOPHIA GROVER | 1.000 | 1.000 | 0.000 | 1 | False |

## 4b. Movers between communities

_Find HCPs whose community membership splits across runs: candidate movers between groups._

- **anchored**: 321
- **multi-community mover**: 57
- **diffuse mover**: 27
- **data-thin mover**: 95
- **runs_used**: 250
- **top_multi_community_movers**: ['Paolo F Caimi (10: Weill Cornell group 29%; 2: Mayo Clinic group 27%; 3: Ohio State group 25%)', 'Craig Sauter (2: Mayo Clinic group 30%; 10: Weill Cornell group 28%; 3: Ohio State group 24%)', 'Brad Steven Kahl (10: Weill Cornell group 30%; 3: Ohio State group 26%; 2: Mayo Clinic group 24%)', 'Mohammad Alhomoud (9: MD Anderson group 40%; 10: Weill Cornell group 26%; 6: Memorial Sloan Kettering group 26%)', 'Bita Fakhri (10: Weill Cornell group 41%; 3: Ohio State group 36%)', 'Amanda Fishback Cashen (9: MD Anderson group 41%; 3: Ohio State group 22%; 1: Cleveland Clinic group 18%)', 'Joshua Brody (12: City of Hope group 41%; 3: Ohio State group 31%)', 'Samuel Yamshon (9: MD Anderson group 43%; 10: Weill Cornell group 27%)']
- runtime: 0.0s

| display_name | institution | mover_class | mover_score | community_split | publications |
|---|---|---|---|---|---|
| KIRSTEN MARIE BOUGHAN | Louis Stokes Cleveland VA Medical Center | data-thin mover | 0.720 | 10: Weill Cornell group 28%; 3: Ohio State group 27%; 2: Mayo Clinic group 21% | 2.000 |
| TAYLOR BROOKS | Cleveland Clinic | data-thin mover | 0.712 | 10: Weill Cornell group 29%; 3: Ohio State group 28%; 2: Mayo Clinic group 25% | 3.000 |
| PAOLO F CAIMI | Cleveland Clinic | multi-community mover | 0.708 | 10: Weill Cornell group 29%; 2: Mayo Clinic group 27%; 3: Ohio State group 25% | 16.000 |
| DILAN ANIL PATEL | WashU / Siteman | data-thin mover | 0.700 | 10: Weill Cornell group 30%; 3: Ohio State group 24%; 2: Mayo Clinic group 20% | 2.000 |
| CRAIG SAUTER | Cleveland Clinic | multi-community mover | 0.696 | 2: Mayo Clinic group 30%; 10: Weill Cornell group 28%; 3: Ohio State group 24% | 15.000 |
| BRAD STEVEN KAHL | WashU / Siteman | multi-community mover | 0.696 | 10: Weill Cornell group 30%; 3: Ohio State group 26%; 2: Mayo Clinic group 24% | 11.000 |
| SARAH RUTHERFORD | Weill Cornell | data-thin mover | 0.644 | 10: Weill Cornell group 36%; 3: Ohio State group 26%; 2: Mayo Clinic group 22% | 3.000 |
| KEREN OSMAN | Other / unresolved | data-thin mover | 0.628 | 12: City of Hope group 37%; 3: Ohio State group 25%; 10: Weill Cornell group 21% | 2.000 |
| KOEN VAN BESIEN | University Hospitals | data-thin mover | 0.624 | 9: MD Anderson group 38%; 10: Weill Cornell group 34%; 6: Memorial Sloan Kettering group 20% | 2.000 |
| AMIR S STEINBERG | New York Medical College | data-thin mover | 0.604 | 12: City of Hope group 40%; 3: Ohio State group 26%; 10: Weill Cornell group 21% | 3.000 |
| JIA RUAN | Weill Cornell | data-thin mover | 0.600 | 9: MD Anderson group 40%; 10: Weill Cornell group 27%; 6: Memorial Sloan Kettering group 19% | 2.000 |
| MOHAMMAD ALHOMOUD | Memorial Sloan Kettering | multi-community mover | 0.596 | 9: MD Anderson group 40%; 10: Weill Cornell group 26%; 6: Memorial Sloan Kettering group 26% | 7.000 |
| BITA FAKHRI | Stanford | multi-community mover | 0.592 | 10: Weill Cornell group 41%; 3: Ohio State group 36% | 5.000 |
| AMANDA FISHBACK CASHEN | WashU / Siteman | multi-community mover | 0.588 | 9: MD Anderson group 41%; 3: Ohio State group 22%; 1: Cleveland Clinic group 18% | 6.000 |
| JOSHUA BRODY | Other / unresolved | multi-community mover | 0.588 | 12: City of Hope group 41%; 3: Ohio State group 31% | 5.000 |
| IZIDORE LOSSOS | Miami / Sylvester | data-thin mover | 0.584 | 3: Ohio State group 42%; 9: MD Anderson group 23%; 10: Weill Cornell group 18%; 2: Mayo Clinic group 17% | 4.000 |
| WEIYUN Z AI | UCSF | data-thin mover | 0.580 | 10: Weill Cornell group 42%; 3: Ohio State group 32% | 4.000 |
| SAMUEL YAMSHON | Weill Cornell | multi-community mover | 0.568 | 9: MD Anderson group 43%; 10: Weill Cornell group 27% | 11.000 |
| PETER MARTIN | Weill Cornell | multi-community mover | 0.568 | 9: MD Anderson group 43%; 10: Weill Cornell group 27% | 10.000 |
| TSIPORAH B SHORE | Weill Cornell | multi-community mover | 0.568 | 9: MD Anderson group 43%; 10: Weill Cornell group 27% | 5.000 |
| CAITLIN GRIBBIN | Weill Cornell | data-thin mover | 0.568 | 9: MD Anderson group 43%; 10: Weill Cornell group 28% | 2.000 |
| CATHERINE SIBYL DIEFENBACH | Other / unresolved | multi-community mover | 0.556 | 4: Penn / Abramson group 44%; 1: Cleveland Clinic group 29% | 6.000 |
| JEFF PORTER SHARMAN | Willamette Valley Cancer Institute | data-thin mover | 0.548 | 3: Ohio State group 45%; 10: Weill Cornell group 42% | 2.000 |
| SANGHEE HONG | Duke University School of Medicine | data-thin mover | 0.496 | 2: Mayo Clinic group 50%; 8: Fred Hutch / UW group 43% | 3.000 |
| JEAN LOUISE KOFF | Emory / Winship | data-thin mover | 0.492 | 9: MD Anderson group 51%; 2: Mayo Clinic group 26%; 10: Weill Cornell group 16% | 4.000 |

## 5. Leave-one-axis-out importance

_Drop one axis at a time, renormalize, and measure how much the ranking moves._

- **most_important_axis_academic_authority**: prestige
- **most_important_axis_network_connector**: bridging
- **most_important_axis_rising_voice**: momentum
- runtime: 0.0s

| composite | axis | weight | spearman_vs_full | top50_overlap | mean_abs_rank_shift_top50 | marginal_spearman_axis_vs_score | importance_rank |
|---|---|---|---|---|---|---|---|
| academic_authority | prestige | 0.389 | 0.670 | 0.440 | 47.020 | 0.806 | 1.000 |
| academic_authority | leadership | 0.222 | 0.911 | 0.680 | 23.360 | 0.236 | 2.000 |
| academic_authority | impact | 0.278 | 0.841 | 0.720 | 18.740 | 0.453 | 3.000 |
| academic_authority | momentum | 0.056 | 0.994 | 0.960 | 6.440 | 0.140 | 4.000 |
| academic_authority | bridging | 0.056 | 0.997 | 0.980 | 3.220 | 0.612 | 5.000 |
| network_connector | bridging | 0.444 | 0.864 | 0.720 | 17.280 | 0.914 | 1.000 |
| network_connector | leadership | 0.111 | 0.980 | 0.840 | 8.520 | 0.199 | 2.000 |
| network_connector | momentum | 0.111 | 0.979 | 0.880 | 8.180 | 0.301 | 3.000 |
| network_connector | prestige | 0.222 | 0.936 | 0.800 | 8.020 | 0.773 | 4.000 |
| network_connector | impact | 0.111 | 0.979 | 0.920 | 5.860 | 0.188 | 5.000 |
| rising_voice | momentum | 0.444 | 0.564 | 0.300 | 66.620 | 0.844 | 1.000 |
| rising_voice | prestige | 0.167 | 0.952 | 0.780 | 15.260 | 0.434 | 2.000 |
| rising_voice | leadership | 0.111 | 0.981 | 0.760 | 13.140 | 0.139 | 3.000 |
| rising_voice | impact | 0.167 | 0.955 | 0.820 | 12.920 | 0.235 | 4.000 |
| rising_voice | bridging | 0.111 | 0.989 | 0.860 | 6.920 | 0.497 | 5.000 |

## 6. Weight perturbation

_Sample weights near each composite (Dirichlet) and uniformly over its axes; count top-k stays._

- **academic_authority_mean_l1_shift_near**: 0.258
- **academic_authority_mean_l1_shift_uninformative**: 0.826
- **academic_authority_robust_leaders**: 12
- **academic_authority_weight_sensitive**: 14
- **academic_authority_top25_under_any_weights**: 2
- **network_connector_mean_l1_shift_near**: 0.266
- **network_connector_mean_l1_shift_uninformative**: 0.804
- **network_connector_robust_leaders**: 16
- **network_connector_weight_sensitive**: 11
- **network_connector_top25_under_any_weights**: 2
- **rising_voice_mean_l1_shift_near**: 0.266
- **rising_voice_mean_l1_shift_uninformative**: 0.795
- **rising_voice_robust_leaders**: 11
- **rising_voice_weight_sensitive**: 22
- **rising_voice_top25_under_any_weights**: 2
- runtime: 0.2s

## 7. Collinearity and volume loading

_Show which features are the same signal, and whether volume-loading changes the leaders._

- **redundant_pairs_rho_ge_0_85**: ['strength~pagerank (0.97)', 'publications~strength (0.90)', 'publications~pagerank (0.90)', 'pagerank~within_module_z (0.86)']
- **highest_vif**: strength (24.2)
- **academic_authority_top50_overlap_if_volume_loaded**: 0.98
- **network_connector_top50_overlap_if_volume_loaded**: 1.0
- **rising_voice_top50_overlap_if_volume_loaded**: 0.96
- runtime: 0.0s

| composite | prestige_axis_primary | prestige_axis_volume_loaded | spearman_loaded_vs_primary | top50_overlap_loaded_vs_primary | spearman_primary_vs_publication_count | spearman_loaded_vs_publication_count |
|---|---|---|---|---|---|---|
| academic_authority | pagerank | pagerank+strength+degree+publications | 0.980 | 0.980 | 0.753 | 0.761 |
| network_connector | pagerank | pagerank+strength+degree+publications | 0.994 | 1.000 | 0.717 | 0.714 |
| rising_voice | pagerank | pagerank+strength+degree+publications | 0.997 | 0.960 | 0.368 | 0.365 |

| feature | r2_from_others | vif |
|---|---|---|
| strength | 0.959 | 24.170 |
| pagerank | 0.957 | 23.241 |
| recent_publications | 0.951 | 20.313 |
| publications | 0.942 | 17.163 |
| degree | 0.857 | 6.976 |
| within_module_z | 0.830 | 5.875 |
| recent_share | 0.822 | 5.605 |
| participation | 0.621 | 2.641 |
| betweenness | 0.590 | 2.441 |
| senior_rate | 0.160 | 1.190 |
| mean_citation_pct | 0.144 | 1.169 |

## 8. Face validity vs weak labels

_Agreement with weak external labels. A sanity check, never validation of influence._

- **curated_seed_best**: publications AUC 0.95 [0.92, 0.97]
- **curated_seed_publication_count_auc**: 0.95
- **guideline_panel_best**: pagerank AUC 0.87 [0.76, 0.95]
- **guideline_panel_publication_count_auc**: 0.83
- runtime: 1.0s

| label | score | auc | auc_ci_low | auc_ci_high | precision_at_25 | lift_at_50 |
|---|---|---|---|---|---|---|
| curated_seed | publications | 0.948 | 0.923 | 0.969 | 0.760 | 6.364 |
| curated_seed | pagerank | 0.929 | 0.882 | 0.963 | 0.760 | 5.682 |
| curated_seed | baseline_exploratory_score (published) | 0.926 | 0.889 | 0.957 | 0.560 | 5.909 |
| curated_seed | academic_authority | 0.922 | 0.888 | 0.952 | 0.520 | 6.364 |
| curated_seed | network_connector | 0.911 | 0.864 | 0.951 | 0.680 | 5.682 |
| curated_seed | equal_weight_consensus | 0.888 | 0.843 | 0.930 | 0.520 | 5.000 |
| curated_seed | betweenness | 0.884 | 0.826 | 0.935 | 0.800 | 6.364 |
| curated_seed | rising_voice | 0.758 | 0.684 | 0.820 | 0.240 | 2.500 |
| curated_seed | participation | 0.742 | 0.670 | 0.804 | 0.280 | 2.955 |
| curated_seed | senior_rate | 0.646 | 0.572 | 0.713 | 0.160 | 1.364 |
| curated_seed | mean_citation_pct | 0.566 | 0.512 | 0.622 | 0.000 | 0.000 |
| curated_seed | recent_share | 0.520 | 0.443 | 0.593 | 0.040 | 0.682 |
| guideline_panel | pagerank | 0.869 | 0.757 | 0.952 | 0.320 | 5.625 |
| guideline_panel | baseline_exploratory_score (published) | 0.839 | 0.730 | 0.927 | 0.200 | 5.000 |
| guideline_panel | network_connector | 0.837 | 0.705 | 0.932 | 0.240 | 6.250 |
| guideline_panel | publications | 0.833 | 0.715 | 0.940 | 0.280 | 5.625 |
| guideline_panel | betweenness | 0.828 | 0.698 | 0.932 | 0.320 | 5.625 |
| guideline_panel | academic_authority | 0.819 | 0.719 | 0.912 | 0.200 | 3.750 |
| guideline_panel | equal_weight_consensus | 0.786 | 0.651 | 0.902 | 0.200 | 4.375 |
| guideline_panel | participation | 0.761 | 0.634 | 0.869 | 0.200 | 3.750 |
| guideline_panel | rising_voice | 0.697 | 0.556 | 0.823 | 0.080 | 2.500 |
| guideline_panel | senior_rate | 0.548 | 0.416 | 0.682 | 0.040 | 0.625 |
| guideline_panel | mean_citation_pct | 0.532 | 0.440 | 0.640 | 0.000 | 0.625 |
| guideline_panel | recent_share | 0.521 | 0.387 | 0.642 | 0.040 | 1.250 |

## 9. Temporal holdout

_Score from papers through the cutoff year only; test against what happened afterward._

- **cutoff_year**: 2022
- **hcps_without_pre_period_papers**: 80
- **pre_period_edges**: 3768
- **post_period_new_edges**: 5610
- **scores_beating_volume_on_publications_2023_2025**: []
- **best_on_publications_2023_2025**: network_connector (no impact) (rho 0.43, delta +0.04)
- **scores_beating_volume_on_new_coauthors_2023_2025**: ['academic_authority (no impact)', 'network_connector', 'network_connector (no impact)', 'pagerank alone']
- **best_on_new_coauthors_2023_2025**: network_connector (no impact) (rho 0.28, delta +0.13)
- **best_on_guideline_panel**: pagerank alone AUC 0.82
- **volume_null_guideline_panel_auc**: 0.8
- runtime: 3.1s
- cells read: Spearman rho (change versus the volume-only null [95% bootstrap CI])

| score | publications_2023_2025 | new_coauthors_2023_2025 | guideline_panel_auc |
|---|---|---|---|
| academic_authority | 0.37 (-0.02 [-0.07, +0.03]) | 0.18 (+0.02 [-0.03, +0.07]) | 0.81 [0.68, 0.91] |
| academic_authority (no impact) | 0.37 (-0.02 [-0.06, +0.03]) | 0.24 (+0.08 [+0.03, +0.13]) | 0.79 [0.65, 0.91] |
| network_connector | 0.42 (+0.03 [-0.01, +0.07]) | 0.25 (+0.09 [+0.05, +0.14]) | 0.81 [0.70, 0.92] |
| network_connector (no impact) | 0.43 (+0.04 [-0.00, +0.09]) | 0.28 (+0.13 [+0.08, +0.18]) | 0.81 [0.69, 0.91] |
| rising_voice | 0.22 (-0.17 [-0.25, -0.09]) | 0.14 (-0.02 [-0.10, +0.07]) | 0.68 [0.55, 0.80] |
| rising_voice (no impact) | 0.23 (-0.15 [-0.25, -0.07]) | 0.19 (+0.03 [-0.06, +0.13]) | 0.65 [0.51, 0.78] |
| publications (volume-only null) | 0.39 (+0.00 [+0.00, +0.00]) | 0.16 (+0.00 [+0.00, +0.00]) | 0.80 [0.69, 0.90] |
| pagerank alone | 0.40 (+0.01 [-0.02, +0.04]) | 0.20 (+0.05 [+0.01, +0.08]) | 0.82 [0.71, 0.93] |
| mean_citation_pct alone | 0.02 (-0.37 [-0.46, -0.27]) | -0.15 (-0.30 [-0.39, -0.21]) | 0.61 [0.52, 0.69] |

## 10. Community interpretability audit

_Label every community, including unstable ones, with a tier, archetype, theme, and facts._

- **communities**: 17
- **firm (8)**: ['Cleveland Clinic – Vanderbilt network', 'Penn / Abramson orbit', 'Mass General Brigham – Dana-Farber network (Northeast)', 'Memorial Sloan Kettering orbit', 'Fred Hutch / UW orbit', 'MD Anderson orbit', 'Moffitt orbit', 'City of Hope orbit']
- **provisional (4)**: ['Mayo Clinic orbit', 'Ohio State – Northwestern / Lurie network (Midwest)', 'Stanford orbit', 'Baylor orbit']
- **unstable (1)**: ['Loose Weill Cornell – Cleveland Clinic network']
- **outside main network (4)**: ['Isolated pair at University of California Davis Comprehensive Cancer Center, coauthors only with each other', 'Isolated: Matthew J Barth (Roswell Park), no coauthorship with the cohort', 'Isolated: Reinhold Munker (University of Kentucky HealthCare), no coauthorship with the cohort', 'Isolated: David E Avigan (Beth Israel Deaconess Medical Center), no coauthorship with the cohort']
- **leader_dependent**: 5
- runtime: 0.1s

| community | label | tier | archetype | size | theme | seed_consensus | jaccard_literature_drop | flags | leaders |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Cleveland Clinic – Vanderbilt network | firm | multi-institution network | 61 | axi-cel (Yescarta) 1.8x, brexu-cel (Tecartus) 1.6x; outpatient, leukoencephalopathy, multifocal, lines systemic | 0.925 | 0.755 | leader-dependent: breaks up without Olalekan Olaniyi Oluwole | OLALEKAN OLANIYI OLUWOLE; BRIAN THOMAS HILL; LAZAROS J LEKAKIS |
| 2 | Mayo Clinic orbit | provisional | anchored network | 56 | brexu-cel (Tecartus) 1.5x; lymphoid malignancies, prognosis, checkpoint inhibitors, autologous stem | 0.858 | 0.729 |  | SAYED MEHDI HUSSAIN HAMADANI; MOHAMED A KHARFAN DABAJA; YI LIN |
| 3 | Ohio State – Northwestern / Lurie network (Midwest) | provisional | multi-institution network | 55 | inhibitors, survival, reveals, late | 0.934 | 0.711 | leader-dependent: breaks up without Narendranath Epperla | NARENDRANATH EPPERLA; REEM KARMALI; NIRAV N SHAH |
| 4 | Penn / Abramson orbit | firm | anchored network | 53 | tisa-cel (Kymriah) 3.8x; children, adults, young, acute lymphoblastic | 0.973 | 0.893 |  | STEPHEN J SCHUSTER; PETER RIEDELL; JOSEPH PATRICK MCGUIRK |
| 5 | Mass General Brigham – Dana-Farber network (Northeast) | firm | multi-institution network | 49 | liso-cel (Breyanzi) 1.8x; cardiovascular, cns, receiving, presentation | 0.849 | 0.822 |  | CARON ALYCE JACOBSON; MATTHEW JOHN FRIGAULT; JEREMY S ABRAMSON |
| 6 | Memorial Sloan Kettering orbit | firm | single-institution orbit | 44 | commercial, mortality, scholar-5, prognostic index | 0.988 | 0.911 |  | MIGUEL A PERALES; MARIA LIA PALOMBA; GUNJAN LALITCHANDRA SHAH |
| 7 | Stanford orbit | provisional | anchored network | 37 | neurotoxicity syndrome, remissions, circulating dna, imaging | 0.961 | 0.736 |  | DAVID BERNARD MIKLOS; AARON PAUL RAPOPORT; SAURABH DAHIYA |
| 8 | Fred Hutch / UW orbit | firm | single-institution orbit | 32 | liso-cel (Breyanzi) 1.8x; hiv | 0.867 | 0.765 | leader-dependent: breaks up without Mazyar Shadman | MAZYAR SHADMAN; DAVID G MALONEY; JORDAN GAUTHIER |
| 9 | MD Anderson orbit | firm | single-institution orbit | 30 | brexu-cel (Tecartus) 1.6x, axi-cel (Yescarta) 1.5x; mantle, inhibitor, scholar-5, characterization | 0.972 | 0.818 | leader-dependent: breaks up without Sattva S Neelapu | SATTVA S NEELAPU; SAIRAH AHMED; LORETTA J NASTOUPIL |
| 10 | Loose Weill Cornell – Cleveland Clinic network | unstable | multi-institution network | 25 | review meta-analysis, systematic, myeloma, profiles | 0.565 | 0.290 |  | CRAIG SAUTER; PAOLO F CAIMI; BRAD STEVEN KAHL |
| 11 | Moffitt orbit | firm | single-institution orbit | 22 | axi-cel (Yescarta) 2.0x, tisa-cel (Kymriah) 1.6x, brexu-cel (Tecartus) 1.5x; car-hematotox, infections, circulating, change | 0.937 | 0.897 |  | FREDERICK LUNDRY LOCKE; JULIO C CHAVEZ; MICHAEL DAVID JAIN |
| 12 | City of Hope orbit | firm | single-institution orbit | 21 | epcoritamab | 1.000 | 0.798 | leader-dependent: breaks up without Alex Herrera | ALEX HERRERA; GEOFFREY SHOUSE; TANYA SIDDIQI |
| 13 | Baylor orbit | provisional | anchored network | 10 | cd30, hodgkin, cd30-directed, anti-cd30 | 0.840 | 0.677 |  | NATALIE SOPHIA GROVER; HELEN HESLOP; PREMAL DILIP LULLA |
| 14 | Isolated pair at University of California Davis Comprehensive Cancer Center, coauthors only with each other | outside main network | outside main network | 2 |  | 1.000 | 0.998 |  | NASEEM SHAMS ESTEGHAMAT; JOSEPH M TUSCANO |
| 15 | Isolated: Matthew J Barth (Roswell Park), no coauthorship with the cohort | outside main network | outside main network | 1 |  | 1.000 | 1.000 |  | MATTHEW J BARTH |
| 16 | Isolated: Reinhold Munker (University of Kentucky HealthCare), no coauthorship with the cohort | outside main network | outside main network | 1 |  | 1.000 | 1.000 |  | REINHOLD MUNKER |
| 17 | Isolated: David E Avigan (Beth Israel Deaconess Medical Center), no coauthorship with the cohort | outside main network | outside main network | 1 |  | 1.000 | 1.000 |  | DAVID E AVIGAN |

| community | tier | tier_reason | drifts_to |
|---|---|---|---|
| 1 | firm | stable across seeds and literature perturbation |  |
| 2 | provisional | changes when 10% of papers are dropped (Jaccard 0.73) | Loose Weill Cornell – Cleveland Clinic network (13% co-assignment); Fred Hutch / UW orbit (8% co-assignment) |
| 3 | provisional | changes when 10% of papers are dropped (Jaccard 0.71) | Loose Weill Cornell – Cleveland Clinic network (15% co-assignment); Baylor orbit (9% co-assignment) |
| 4 | firm | stable across seeds and literature perturbation |  |
| 5 | firm | stable across seeds and literature perturbation |  |
| 6 | firm | stable across seeds and literature perturbation |  |
| 7 | provisional | changes when 10% of papers are dropped (Jaccard 0.74) | Cleveland Clinic – Vanderbilt network (21% co-assignment) |
| 8 | firm | stable across seeds and literature perturbation |  |
| 9 | firm | stable across seeds and literature perturbation |  |
| 10 | unstable | members change community across seeds (consensus 0.57); changes when 10% of papers are dropped (Jaccard 0.29) | MD Anderson orbit (16% co-assignment); Ohio State – Northwestern / Lurie network (Midwest) (15% co-assignment) |
| 11 | firm | stable across seeds and literature perturbation |  |
| 12 | firm | stable across seeds and literature perturbation |  |
| 13 | provisional | changes when 10% of papers are dropped (Jaccard 0.68) | Ohio State – Northwestern / Lurie network (Midwest) (9% co-assignment); Loose Weill Cornell – Cleveland Clinic network (6% co-assignment) |
| 14 | outside main network | only 2 member(s); too small to test |  |
| 15 | outside main network | only 1 member(s); too small to test |  |
| 16 | outside main network | only 1 member(s); too small to test |  |
| 17 | outside main network | only 1 member(s); too small to test |  |

## Edge weightings

- **fractional**: sum over shared papers of 1/(author_count - 1); the published weighting
- **binary**: one per coauthor pair regardless of how many papers
- **count**: number of shared papers
- **fractional_min2**: fractional weight, keeping only pairs with at least two shared papers
