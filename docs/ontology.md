# The design ontology

How Atelier-Synthesis is put together: what each layer is for, what grounds it,
and what the first domain will look like when it lands.

This is the document to read before adding anything to the graph. The rules it
sets are not advisory — `scripts/check_ontology.py` enforces the ones that can
be checked mechanically.

---

## The shape of it

```
text ──▶ mention detection ──▶ candidate generation ──▶ type constraint ──▶ anchor
           (spaCy NER)           (wbsearchentities)      (the ontology      (QID + local
                                                                below)          IRI + provenance)
                                                                 │
                                                          ┌──────▼───────┐
                                                          │  Tree of     │  domains route the text
                                                          │  Knowledge   │  to the right ontology
                                                          └──────┬───────┘
                                                                 │
                                    ┌────────────────────────────┼────────────────────────┐
                                    │                            │                        │
                            ┌───────▼────────┐          ┌────────▼────────┐      ┌────────▼────────┐
                            │ detail         │          │ detail          │      │ Wikidata       │
                            │ ontology       │          │ ontology        │      │ concrete       │
                            │ (BFO-grounded) │          │ (BFO-grounded)  │      │ classes +      │
                            │                │          │                 │      │ properties     │
                            │ occupations    │          │ …               │      │                │
                            └────────────────┘          └─────────────────┘      └─────────────────┘
                                    │
                            ┌───────▼────────────────────────────────────────────────┐
                            │ graph: triples in PostgreSQL, SPARQL via Oxigraph     │
                            │ vectors/embeddings in PostgreSQL, same rows           │
                            └────────────────────────────────────────────────────────┘
```

Four layers, four jobs. They are deliberately separate so each can be replaced
without redoing the others.

| Layer | Job | Format |
|---|---|---|
| **Tree of Knowledge** | which subject area a thing belongs to | SKOS concept scheme |
| **BFO** | what kind of thing it is | OWL, imported by every detail ontology |
| **Wikidata** | the concrete class, and the relation vocabulary | QIDs + property IDs |
| **Detail ontologies** | the actual content, one per domain | OWL/Turtle, ours |

---

## Why the Tree of Knowledge is a SKOS scheme and not an OWL class tree

A subject area — physics, politics, occupations — is not a kind of thing. It is
a *region of the knowledge space*. BFO has no class for that, and inventing one
would be a category error dressed up as ontology.

A taxonomy of such regions is exactly what SKOS is for: `skos:Concept` in a
`skos:ConceptScheme`, arranged with `skos:broader`. So:

- `ontology/tok.ttl` is the scheme. Concepts are
  `http://atelier.local/ontology/tok.ttl#HumanOccupations` and friends.
- Each branch names the detail ontology that will eventually be fleshed out for
  it, via `atelier:detailOntology` — the one property this project owns.
- BFO does not appear in `tok.ttl` at all, because a domain has nothing to
  ground. BFO grounds the *terms inside* the detail ontologies.

That split is the reason the two layers can grow independently: the tree can
gain branches without touching a single detail ontology, and a detail ontology
can be rewritten without renumbering the tree.

## Why BFO is the detail ontology

BFO answers *what kinds of things exist and how they relate*, and it does it
with a vocabulary small enough that everyone agrees on it: continuant vs
occurrent, material entity vs information content entity, process vs role vs
disposition.

Every detail ontology imports it, so a term means the same thing wherever it
appears. It also gives us the distinctions the domain needs. The occupations
domain needs three things that are easy to conflate:

| Thing | BFO class | IRI |
|---|---|---|
| "miner" as a job type | role (realizable entity) | `BFO:0000023` |
| this shift, this mine, this seam | process | `BFO:0000015` |
| the ability to read a seam | disposition | `BFO:0000016` |
| the person | material entity | `BFO:0000040` |

A skill is not a job. An activity is not a job type. The ontology says so, and
the graph can then be asked questions like "what dispositions does a miner
have?" without a hand-written join.

Note the trap recorded in [sources.md](sources.md): `BFO:0000102` "occupies"
does not exist. Use `RO:0000056` (participates in) or BFO-2020's `BFO:0000200`.

## Why the predicates are Wikidata property IDs

`wdt:P106` for occupation, `wdt:P279` for subclass of, `wdt:P919` for a SOC
code. Writing predicates as Wikidata property IDs means the graph federates
with the rest of the world and needs no mapping table to be understood
elsewhere. It also means we get the "occupation" join for free: Wikidata's
`P106` already links people to roles, so our own occupations can carry
`owl:sameAs` to the Wikidata item and inherit the edges.

---

## The graph basis

**Decided:** PostgreSQL is the system of record, and RDF lives in it. SPARQL is
served by Oxigraph's engine. Embeddings and vectors sit in the same database.

**Why Postgres.** It is already running, it already holds the portfolio's
relational data, it is where `pgvector` lives, and it survives restarts and
failover. "Highest availability" is the requirement, and that is a Postgres
property, not an RDF-store property. Adding a second database would mean two
things to back up, two to secure, and a join between them.

**The Oxigraph part.** Two ways to do it:

| | `pg_knowledge_base` | Oxigraph standalone |
|---|---|---|
| Shape | PostgreSQL 19 extension embedding Oxigraph's Rust SPARQL stack; RDF in ordinary Postgres tables (`kb.quads(g,s,p,o)`, `kb.terms`) | Oxigraph's own store (RocksDB), separate process |
| SPARQL | `kb.sparql()` / `kb.sparql_update()` inside the database; a background worker exposes SPARQL 1.1 + Graph Store Protocol over HTTP, authenticated by `pg_hba.conf` | Oxigraph's own HTTP server |
| Vectors | same database, same transaction, `R2RML` maps existing tables into the graph | second database, join on URI |
| Durability | WAL, hot standby, logical replication, `pg_dump`, point-in-time recovery — all native | own backup story |
| Cost | needs PostgreSQL 19 and `shared_preload_libraries`, so a restart of the remote host | no host changes |
| Load speed | much slower to bulk load (43.8 s vs 1.5 s on 3.6M triples) and heavier on disk (1613 MB vs 324 MB) | fast |
| Maturity | a personal experiment, not a released extension | released and widely used |

**Recommendation:** `pg_knowledge_base` if the remote PostgreSQL can move to 19
and take the extension — it is the only option that gives one database, one
transaction, one backup, and SPARQL plus vectors together. Otherwise Oxigraph
standalone with Postgres holding the vector side and the two joined on URI.

Two things to know either way: the extension has **no `SERVICE` federation**
(Oxigraph proper does), and concurrent writers can conflict on the unique quad
index.

**What we do not know yet:** the version of PostgreSQL on the remote host. It is
reached over an SSH tunnel and no local `psql` exists, so it has not been
checked. That is the first thing to check.

---

## Resolving text to Wikidata entities

The pipeline, in the order it has to run:

1. **Mention detection.** Candidate spans in the text. spaCy is the obvious
   tool; no repo in the portfolio has any NER or entity-linking code yet, so
   this is genuinely new work rather than a reuse.
2. **Candidate generation.** `wbsearchentities` per mention — label, alias,
   description. Cheap, no key needed.
3. **Type constraint.** The part the ontology earns its keep. A mention is
   only a valid candidate if its Wikidata class is compatible with what the
   context expects: in an occupation context, the candidate should be a
   subclass of `Q12737077` (occupation), and its BFO grounding should match
   the role/process/disposition distinction. Without this step, "miner" resolves
   to a coal-mining device about as often as to a person.
4. **Anchor.** Mint `http://atelier.local/ontology/entity/Q123` with
   `owl:sameAs <http://www.wikidata.org/entity/Q123>`, and record the
   provenance: which span, which candidates were considered, which was chosen,
   how confident.

Resolution is separate from ingestion, and it is *evidenced*: the provenance is
part of the record, not a debug log. Stuart's `multitudes` project draws the
line explicitly — it does not merge entities, resolution is a separate,
evidenced process — and that is the right line here.

Reusable rather than new, from the portfolio:

| From | What to take |
|---|---|
| `multitudes/server/src/ai/wikidata.ts` | external-id-first QID matching, `PLATFORM_PROPERTY` map, `resolveEntity()` |
| `git-suite/ui/backend/services/wikidata.py` | SPARQL client with a stop-set, retries, and a mandatory User-Agent |
| `marvel-ontology/build_wikidata.py` | the resolution taxonomy — label / alias / ambiguous / none / override — and the hand-curated overrides file |
| `blackbook/tools/wikidata_match.py` | map a field to a property, verify it live, write the mapping down |

---

## The first domain: occupations and activities

Not yet built. This is the design it will be built to.

**The shape.** Three layers of thing, all grounded in BFO:

- **Occupations** — the job types: miner, farmer, gatherer, technician. Roles
  (`BFO:0000023`), mirrored from O\*NET-SOC 2019 (1,016 occupations, four
  levels, codes like `11-1011.00`).
- **Activities** — the processes those jobs are made of: mining, farming,
  gathering, repairing. Processes (`BFO:0000015`), reached through O\*NET's
  task and work-activity tables.
- **Skills** — the dispositions the activities call on: reading a seam, judging
  a harvest, calibrating an instrument. Dispositions (`BFO:0000016`).

**The codes, and the distinction that matters.**

- **SOC** classifies *occupations*. This is the primary spine for the domain.
- **SIC** classifies *industries* — what the employer is in, not what the worker
  does. SIC 10xx is Metal Mining; that is the industry a miner works in, and
  the domain needs a way to say so. Wikidata carries SIC well: 1,565 items
  instance of `Q123186574`, 1,749 distinct codes, arranged by `P361`.
- **NAICS** is SIC's successor and the current industrial classification.
- **ISCO-08** is the international occupation classification, for comparison
  with SOC.

So an occupation links to an industry, and the two classifications sit on
opposite sides of that link. Getting this backwards — treating SIC as a job
code — is the most likely way for this domain to be wrong.

**The cross-job skill layer.** O\*NET's Element hierarchy and Work Activities
are the part that is explicitly reusable across occupations: 41 General Work
Activities, 332 Intermediate ones, and `work_activities.csv` keyed by
O\*NET-SOC × Element ID — 74,702 rows across 911 occupations. That table is the
join between "what a miner does" and "what every job needs", and it is the
answer to "skills which are attributable across jobs".

**Wikidata as the join key.** `P919` (SOC), `P3242` (SIC), `P3224` (NAICS),
`P8283` (ISCO-08), `P8734` (O\*NET). Attach them to our terms; do not build
our terms out of them.

**What has to be built before this domain can start.** SIC, NAICS and ISCO-08
have no maintained RDF release — those schemes get minted here, by hand, from
the published tables. See [sources.md](sources.md) for exactly what exists and
what does not.

---

## Namespaces

| Prefix | IRI |
|---|---|
| `atelier:` | `http://atelier.local/ontology/` |
| `tok:` | `http://atelier.local/ontology/tok.ttl#` |
| `skos:` | `http://www.w3.org/2004/02/skos/core#` |
| `bfo:` | `http://purl.obolibrary.org/obo/BFO_` |
| `iao:` | `http://purl.obolibrary.org/obo/IAO_` |
| `ro:` | `http://purl.obolibrary.org/obo/RO_` |
| `wd:` | `http://www.wikidata.org/entity/` |
| `wdt:` | `http://www.wikidata.org/prop/direct/` |
| `onet:` | `https://www.onetcenter.org/rdf/schema/onet/` |

**Our IRI is internal and deliberately unresolvable.** `http://atelier.local/`
is not a real host and nothing is published there. The trade is explicit: the
graph is not federatable and not publishable as-is, and if it ever needs to be,
every IRI changes. That was the choice made for this project; the alternative
was a resolvable base, which costs hosting or a naming decision that has to be
made before any IRI exists.

Terms minted for external code lists, which have no namespace of their own:
`http://atelier.local/vocab/soc/`, `/sic/`, `/naics/`, `/isco/`.

---

## Decided, and not yet decided

**Decided**

- Tree of Knowledge = SKOS scheme of domains, each naming a detail ontology.
- BFO is the detail/grounding layer; every detail ontology imports it.
- Predicates are Wikidata property IDs; classes carry `owl:sameAs` to QIDs.
- PostgreSQL is the system of record; RDF triples live in it; SPARQL via
  Oxigraph's engine; vectors in the same database.
- Our namespace is `http://atelier.local/ontology/`.
- The first domain is occupations and activities, aligned to SOC and ISCO,
  with SIC and NAICS as the industry side, and O\*NET's element/work-activity
  tables as the cross-job skill layer.

**Not decided yet**

- Whether `pg_knowledge_base` or standalone Oxigraph — depends on the remote
  PostgreSQL's version and whether it can be restarted.
- How the detail ontology for occupations is written: one OWL file per
  concept, or one file per scheme with a separate alignment file.
- The domain tree's actual branches — the ones in `tok.ttl` are a scaffold to
  argue with, not a result.
- Whether the agent folders keep their current names, or become domains
  themselves, since an agent's role is a role in the occupations ontology and
  not a domain of knowledge.
