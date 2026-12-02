# Public sources — how to access and reference them

Every external vocabulary this project leans on: where it lives, what licence it
carries, what its identifiers look like, and how we cite it from our own graph.

Read this before adding a fact that came from outside. The rule that matters:
**we reference a source, we do not copy its semantics.** Our own IRIs stay
`http://atelier.local/ontology/`; everything else is a foreign identifier
attached to one of our terms.

---

## The short version

| Source | What it gives us | Machine-readable? | Licence | Access |
|---|---|---|---|---|
| **BFO** | what kinds of things exist | OWL, but **classes only** in the published file | CC BY 4.0 | `raw.githubusercontent.com/BFO-ontology/BFO` |
| **RO** | the relations BFO's file omits | OWL | CC0 | `raw.githubusercontent.com/oborel/obo-relations/master/ro.owl` |
| **Wikidata** | concrete classes, relation properties, the QID join key | yes — API, SPARQL, dumps | CC0 1.0 | `wikidata.org/w/api.php`, `query.wikidata.org/sparql` |
| **SOC** (BLS) | US occupational classification | **no** — PDF/XLSX only | public domain | `bls.gov/soc/2018/` |
| **SIC** (OSHA) | US industrial classification, 1987 | **no** — HTML only | public domain | `osha.gov/data/sic-manual` |
| **NAICS** (Census) | US industrial classification, current | **no** — XLSX only | public domain | `census.gov/naics/` |
| **ISCO-08** (ILO) | international occupational classification | **no** — PDF, and one stray RDF concept | CC BY 4.0 (post-2023 works) | `ilo.org/publications/…isco-08…` |
| **O\*NET** | occupations, tasks, work activities, skills | **yes** — RDF/XML, Turtle, N-Triples, JSON-LD | CC BY 4.0 | `onetcenter.org/dl_files/database/db_31_0_rdfxml.zip` |

Only two of these are RDF-native. Everything else we have to shape ourselves, and
that shaping is the actual work of this project's first domain.

---

## BFO and RO — the grounding layer

**BFO 2.x** is the upper ontology: continuant vs occurrent, material entity vs
information content entity, process vs role vs disposition. Every detail
ontology imports it, so every term in this project sits in a known place.

| What | Where |
|---|---|
| OBO PURL | `http://purl.obolibrary.org/obo/bfo.owl` → redirects to the GitHub release `v2019-08-26/bfo_classes_only.owl` |
| Newer release (ISO 21838-2) | `BFO-ontology/BFO-2020`, tags `release-2024-01-29`, `fol-release-2026-08-06`, file `21838-2/owl/bfo-core.owl` |
| OBO registry entry | `OBOFoundry/OBOFoundry.github.io/master/registry/ontologies.yml` (id `bfo`, `usage_type: owl_import`, `domain: upper`) |
| Licence | CC BY 4.0 (the file says so; obofoundry.org's prose says "CC-by 3.0" — cite the file) |

**The trap.** `bfo_classes_only.owl` — the file the PURL points at — has **35
classes and zero object properties**. Import it and you get the nouns with no
verbs. You must also pull **RO** (`ro.owl`, CC0), or take BFO-2020's `bfo-core.owl`
which carries its relations.

Relations we actually need, with the IRIs verified against the files:

| Relation | IRI |
|---|---|
| realizes | `BFO:0000055` |
| realized in / has realization | `BFO:0000054` — labelled *realized in* in BFO-dev, *has realization* in BFO-2020. Check which release you are importing. |
| has disposition | `RO:0000091` (inverse `RO:0000092`) |
| participates in | `RO:0000056` (inverse `RO:0000057`) |

**`BFO:0000102` "occupies" does not exist.** The PURL 404s. If you need
"worker occupies activity", use `RO:0000056` (participates in), or BFO-2020's
`BFO:0000200` (occupies spatiotemporal region). Do not write `BFO:0000102` on
the strength of memory.

Classes we use. The first group was confirmed present in the published
`bfo_classes_only.owl`; the second was resolved against OLS4's BFO 2.x and is
recorded in `multitudes/ONTOLOGY.md` — re-resolve them the same way before
relying on one.

- In `bfo_classes_only.owl`: `BFO:0000001` entity · `BFO:0000002` continuant ·
  `BFO:0000003` occurrent · `BFO:0000004` independent continuant ·
  `BFO:0000031` generically dependent continuant · `BFO:0000020` specifically
  dependent continuant · `BFO:0000040` material entity · `BFO:0000015` process ·
  `BFO:0000016` disposition · `BFO:0000017` realizable entity.
- From OLS4's BFO 2.x: `BFO:0000023` role · `BFO:0000034` function ·
  `BFO:0000027` object aggregate · `BFO:0000035` process boundary ·
  `BFO:0000008` temporal region · `IAO:0000030` information content entity.

---

## Wikidata — the concrete classes and the join key

Wikidata supplies the *classes* (which are real items) and the *relation
properties* (which are real properties). Predicates are written as Wikidata
property IDs so the graph federates without a mapping table.

**Search** — `wbsearchentities`, the entry point for turning a mention into a
candidate QID:

```
https://www.wikidata.org/w/api.php?action=wbsearchentities
    &search=<text>&language=en&type=item&format=json&formatversion=2&limit=7
```

`limit` runs 0–50 (default 7). Optional: `uselang`, `strictlanguage`,
`continue`, `props=url`, `profile`.

**Fetch** — `wbgetentities` for claims:

```
https://www.wikidata.org/w/api.php?action=wbgetentities&ids=Q42|Q43
    &props=labels|descriptions|aliases|claims|sitelinks&languages=en
```

`ids` takes 50 per call (500 if you are a privileged client). There is **no**
`wbstatements` parameter — claims live at
`entities.Q….claims.P….mainsnak.datavalue.value`.

**Query** — `https://query.wikidata.org/sparql` (the v2 service is
`query-next.wikidata.org`). Limits: 60 s deadline, 30 error queries per minute,
5 parallel queries per IP, HTTP 429 when you exceed them. Send a real
User-Agent; the API etiquette page asks you to.

**Dump** — `https://dumps.wikimedia.org/wikidatawiki/entities/`. Use
`latest-all.json.bz2` (~104 GB), `latest-all.ttl.bz2` or `latest-all.nt.bz2`.
There is **no** `latest-all.rdf.bz2` — don't plan on one.

Licence: CC0 1.0.

### The properties that matter here

| Property | Meaning |
|---|---|
| `P106` | occupation |
| `P425` | field of this occupation |
| `P452` | industry |
| `P919` | **SOC Code (2010)** — external id |
| `P3242` | **SIC code** — external id |
| `P3224` | **NAICS code** — external id |
| `P8283` | **ISCO-08 occupation class** — plain string, not an external id |
| `P8734` | **O\*NET OnLine code** — external id |

### How much is actually there — measured, not assumed

- **"Occupation" is `Q12737077`** ("label applied to a person based on an
  activity they participate in"). `Q28640` is *profession*, a subclass of it.
- **SIC: good.** 1,565 items are instances of `Q123186574` "SIC industry
  classification", carrying 1,749 distinct `P3242` codes, arranged by `P361`.
- **ISCO-08: good.** 613 items are instances of `Q108300140` "occupation group
  according to ISCO-08", reachable through `P106`.
- **SOC: thin.** Only 115 items carry `P919`, all as string literals, and the
  scheme item `Q104863895` has zero instances. **Expect to source the SOC list
  ourselves.**

---

## SIC — US industrial classification (1987)

Still published by OSHA: <https://www.osha.gov/data/sic-manual>, HTML only, no
bulk file, no machine-readable version found. Public domain.

Four levels: Division (letter A–J) → Major Group (2-digit) → Industry Group
(3-digit) → Industry (4-digit).

SIC was retired in favour of NAICS (adopted 1997) but survives in two places
that matter to us: OSHA's enforcement data, and Wikidata, where it is far better
represented than SOC.

**No RDF/OWL/SKOS version of SIC exists that we could verify.** If we want SIC
as a scheme, we mint it ourselves.

## NAICS — US industrial classification (current)

<https://www.census.gov/naics/> — current edition **2022**. The code list is
`2022_NAICS_Structure.xlsx`; there is no official RDF or SKOS version.

Official crosswalks, all spreadsheets:
`https://www.census.gov/naics/concordances/1987_SIC_to_2002_NAICS.xls` (also the
1997 and 2002 pairs), `2012_to_2017_NAICS.xlsx`, `2017_NAICS_to_ISIC_4.xlsx`.
There is **no 2017-or-2022 SIC crosswalk** — the official bridge stops at 2002.

## SOC — US occupational classification (2018)

Current revision is **2018**; 2028 is a future revision.
<https://www.bls.gov/soc/2018/home.htm> publishes `soc_structure_2018.xlsx`,
`soc_2018_manual.pdf` and `soc_2018_definitions.xlsx` — **no RDF, SKOS or OWL**.
Public domain; cite BLS.

bls.gov and census.gov **return 403 to plain curl**. Send a browser-like
User-Agent or fetch through a browser.

**ACDH-CH's `soc.vocabs.acdh.oeaw.ac.at` appears to be dead** — the host
resolves but returns nothing, the ACDH index is behind an anti-bot wall, and
`github.com/ACDH-CH` 404s. Do not build the plan on it.

## ISCO-08 — international occupational classification

<https://www.ilo.org/publications/international-standard-classification-occupations-2008-isco-08-structure>
Four levels: 10 major groups, 43 sub-major, 130 minor, 436 unit groups
(codes 10 → 21 → 211 → 2111). Published 10 May 2012, ISBN 978-92-2-125952-7.

**No official ILO SKOS or RDF for the hierarchy.** `https://metadata.ilo.org/taxonomy/579`
offers RDF/XML but it is a single concept, not the tree.

Licence: CC BY 4.0 for works published on or after 3 May 2023
(<https://www.ilo.org/rights-and-permissions>); ISCO-08's own terms are not
confirmed.

ISCO-08 Vol I contains a correspondence table to ISCO-08's predecessor ISCO-88
(and the reverse). It contains **no** ISCO↔SIC or ISCO↔NACE table.

## O\*NET — occupations, work activities, skills

**The most useful source, and the only one already in RDF.**

Database **31.0**, August 2026.

```
https://www.onetcenter.org/dl_files/database/db_31_0_rdfxml.zip
```

46 RDF/XML files, one per table. Also published as `_nt`, `_turtle`, `_jsonld`
and `_excel` zips; per-table CSVs under `db_31_0_csv/`. Flat files, no API
key needed.

Namespace `https://www.onetcenter.org/rdf/schema/onet/`, resources under
`https://www.onetcenter.org/rdf/resources/onet/` — so an element is
`…/resources/onet/Element/<uuid>` and a task is `…/resources/onet/Task/<uuid>`.

**Content model**: Worker | Job | Market | Workforce Characteristics.

**Work activities** run General → Intermediate → Detailed (41 GWAs, 332 IWAs).
There is **no "Basic Work Activity" tier** in any current release — that name is
pre-2008 O\*NET. Do not write it into the ontology.

**The cross-job skill layer we want** is the *Element* hierarchy plus Work
Activity, Knowledge, Skills and Abilities. `work_activities.csv` is keyed by
O\*NET-SOC × Element ID — 74,702 rows, 41 GWA elements, 911 occupations. That
table is the join between "what a miner does" and "the skills every job needs".

Licence CC BY 4.0 (<https://www.onetcenter.org/license_db.html>) plus
attribution text. The web services have separate limits (5 requests/second,
50,000/day) which bulk download does not.

**O\*NET-SOC 2019** is the occupation list: 23 major, 98 minor, 459 broad,
867 detailed SOC codes, 1,016 O\*NET-SOC occupations, codes like `11-1011.00`.
<https://www.onetcenter.org/taxonomy/2019/list/2019_Occupations.xlsx?fmt=xlsx>
and the SOC crosswalk
<https://www.onetcenter.org/taxonomy/2019/soc/2019_to_SOC_Crosswalk.xlsx?fmt=xlsx>.

---

## SKOS — how classifications get aligned

Namespace `http://www.w3.org/2004/02/skos/core#`. There is no `skos:scheme`;
membership is `skos:inScheme`, and the scheme is the subject of
`skos:hasTopConcept`.

The mapping properties, exactly: `skos:closeMatch`, `skos:exactMatch`,
`skos:broadMatch`, `skos:narrowMatch`, `skos:relatedMatch`. There is no
`skos:broaderMatch`.

Transitivity, because it changes what a reasoner will conclude:
`skos:exactMatch` **is** transitive. `skos:closeMatch` is **not** declared
transitive — deliberate, so that chains of near-misses do not compound into
false identities. `skos:broader`/`skos:narrower` are direct links by
convention; use `skos:broaderTransitive`/`skos:narrowerTransitive` when you want
the closure.

**No open project maps SOC, ISCO, NAICS and SIC together in SKOS.** The
non-SKOS options are `eworx-org/iscoCrosswalks` (R, on CRAN),
`colaberry/WorldOfTaxonomy` (MIT, JSON pairs including `cip_2020↔soc_2018` and
`cfr_title_49↔naics_2022`), and `TorchlightSoftware/naics-sic-crosswalk`
(JSON, unlicensed). The official crosswalk files are the spreadsheets listed
above.

---

## Conventions to copy

- **One concept, one IRI, ours.** Our terms live at
  `http://atelier.local/ontology/`. A foreign identifier is attached to our
  term, never substituted for it.
- **Foreign vocabularies get our own namespace, since theirs often has none.**
  `http://atelier.local/vocab/soc/`, `/sic/`, `/naics/`, `/isco/` — each
  concept carries the code and a pointer to the canonical source URL.
- **Alignment vocabulary, chosen by meaning:**

  | Relation | Use it when |
  |---|---|
  | `skos:exactMatch` | same concept, different coding (SOC 11-1011 ↔ our "Miner") |
  | `skos:closeMatch` | near enough to be useful, not the same thing |
  | `skos:broadMatch` / `skos:narrowMatch` | one code is more specific than the other |
  | `skos:relatedMatch` | same code, different scope or different vintage |

- **Predicates are Wikidata property IDs.** `wdt:P106` for occupation,
  `wdt:P279` for subclass of. That way the graph federates with no mapping table.
- **Never write `skos:broaderMatch` or `skos:narrowerMatch`.** They do not exist.
- **Never write `BFO:0000102`.** See above.
- **Licence text travels with the data.** Every imported scheme gets its
  attribution recorded next to it, not in a file somewhere else.

## Known gaps, stated plainly

- SOC, SIC, NAICS and ISCO-08 have **no** maintained RDF release we could
  verify. We are going to have to mint those schemes ourselves and keep them in
  step with the published tables by hand.
- No SOC↔ISCO crosswalk table was found in a machine-readable form. BLS
  publishes the *process* memo for it, not the table.
- SIC↔NAICS crosswalks stop at 2002.
- ACDH-CH's SOC/SIC/NAICS vocabularies look dead; nothing here depends on them.
