---
name: disclosed-ties
use_when: The user asks what a clinician or a community has disclosed on papers (conflict-of-interest statements and the companies named in them). Never for a question about who pays, paid or funds whom, or how much: that is not in the database and belongs to scope-and-help.
default_edges: coauthor
caveats: [TIES]
---
# Disclosed industry ties

1. Resolve the HCP or community, then pass `scope` and `id` (`"hcp"`, `"community"`, `"community_core"`, `"center"`).
2. `ties_by_manufacturer` and `ties_by_year`. For one HCP, `hcp_ties_papers(npi)` lists the papers where the HCP
   is named with a CAR-T manufacturer.
3. The map already shows the HCP or community with co-authorship links. You do not need `set_map`.
4. Each query draws its own panel: bars by company, a line by year, a table of papers.

The tool never shows the statement text. Publication year is not the year of the relationship. "No statement" and
"not named" are different: use the words the data returns. A disclosure says a company was named, never that
money was paid: the database holds no payment amounts, so do not state or imply any.
