# Published data

Processed files are copied byte-for-byte from the complete original local release.
Source collection dates, service years, source publication dates, and computed
timestamps are separate fields; directory dates label snapshots, not service years.

## Tables

| File | Grain / role |
|---|---|
| `processed/2026-10-09/hcps.csv` | 500 selected HCPs, one row per verified individual NPI |
| `processed/2026-10-09/publications.csv` | 3,363 corpus publications, keyed by PMID; eligibility flag retained |
| `processed/2026-10-09/authorships.csv` | 4,991 HCP–publication links with identity evidence |
| `processed/2026-10-09/coauthor_edges.csv` | 9,378 observed undirected coauthorship edges |
| `processed/2026-10-09/*review*.csv`, `*screening.csv`, `*aliases.csv`, `*crosswalk.csv`, `*changes.csv`, `qualified_reserve.csv`, `withheld_authorships.csv` | Selection, identity, reserve, and historical linkage audits |
| `processed/2026-10-09/social_profiles.csv` | Four dated public-search observations; no follower/engagement metrics |
| `processed/2026-10-15/cms_provider_service.csv` | 3,318 published NPI × service-year × HCPCS × setting rows |
| `processed/2026-10-15/hcp_utilization_features.csv` | 500 HCP-level utilization feature rows, including unobserved HCPs |
| `processed/2026-10-24/cart_centers.csv`, `fact_iec_programs.csv` | 173 CAR-T center hospital CCNs from 2024 MS-DRG 018 discharges and FACT accreditation |
| `processed/2026-10-24/hcp_divisions.csv` | 17,510 US hem/onc NPIs (core, affiliate tiers, referring proxies) with structural links and 2024 treatment markers |
| `processed/2026-10-24/hcp_hospital_affiliations.csv`, `hcp_group_memberships.csv`, `treatment_markers_2024.csv`, `part_d_lymphoma_orals_2024.csv` | Evidence tables behind the division labels |
| `processed/2026-10-24/shared_patient_annual_<2017..2022>_features.csv`, `*_hrr_center_flows.csv` | CareSet DocGraph shared-patient flows to CAR-T centers, per NPI and per referral region (CC BY-NC-SA 4.0, attribution to CareSet Systems, Inc.) |
| `processed/2026-11-19/` (12 tables) | CAR-T treating sites with public volume measures, 340B status of the 173 centers, public evidence of CAR-T involvement by NPI, and Medicare and Medicaid payments for services for all 17,510 universe NPIs; listed in [`VOLUME_BILLING_README.md`](VOLUME_BILLING_README.md) |
| `processed/2026-11-20/` (35 tables) | Extensions of the four dataset categories: authorship and co-authorship beyond the core 500 with citation links and yearly views; Medicare Part B and Part D back to 2017 with state all-payer hospital stays; industry ties disclosed on papers; shared-patient links to centers and core HCPs for 2017–2022 with a 2009–2015 baseline; listed in [`EXTENSIONS_README.md`](EXTENSIONS_README.md) |

All CMS Open Payments data (general payments, research payments, ownership interests) was removed from this
repository on 2026-12-13. The 2026-10-09 snapshot lost `general_payments_2024.csv`, `payment_query_status.csv`
and eight payment columns of `hcps.csv`; the 2026-11-19 and 2026-11-20 snapshots lost their 2019–2025 payment
tables; the 2026-11-11 folder held nothing else and is gone. No published table holds payment data now, and the
KOL scores in `models/kol_runs/` no longer use it.

Metadata JSON files accompany every snapshot. Field definitions are in
`manifests/data_dictionary.csv`,
`manifests/2026-10-15/utilization_data_dictionary.json`, and
`manifests/2026-10-24/division_data_dictionary.json`, and
`manifests/2026-11-19/volume_billing_data_dictionary.json`, and
`manifests/2026-11-20/extensions_data_dictionary.json`. See
[`UTILIZATION_README.md`](UTILIZATION_README.md) for code definitions and missingness,
[`DIVISIONS_README.md`](DIVISIONS_README.md) for the division labels,
[`VOLUME_BILLING_README.md`](VOLUME_BILLING_README.md) for the 2026-11-19 volume and billing tables
and the source terms that keep some columns out of Git, and
[`EXTENSIONS_README.md`](EXTENSIONS_README.md) for the 2026-11-20 extension tables and their source log, and
[`HCP_EXPANSION_SOURCES.md`](HCP_EXPANSION_SOURCES.md) for the source inventory.

## Join keys and interpretation

Store `npi`, `hcp_id`, `pmid`, `record_id`, and `hcpcs_code` as strings. The stable
HCP key is `NPI` followed by the ten-digit NPI. Join authorships to HCPs on `hcp_id`
and publications on `pmid`. Join HCP utilization features on both `hcp_id` and `npi`
with a one-to-one cardinality check. Detailed service rows have a different grain.

Use `uv run kolproject-evaluate` to check the published tables and record their
hashes. It does not call upstream APIs or modify tables. Raw responses, intermediate
caches, legacy seeds, and source request inventories remain local and ignored.
The full collection pipeline requires those inputs and populated identity review
configuration under ignored `configs/local/`. They remain in the same consolidated
working folder as the tracked code. Third-party source content retains its original terms.
