# Atelier-Synthesis
Paired with Atelier-Harness this is a cli program aiming to use conversational agents and a personal graph knowledge base that builds over time semantically linked to wikidata. Inspired by CrewAI the aim is to have folders for agents per "role" that can use tools the end result is to either set up a project or repeatable n8n processes.

## Where things are

| path | what it is |
|---|---|
| [`docs/ontology.md`](docs/ontology.md) | the design: the layers of the graph and what each one is for |
| [`docs/sources.md`](docs/sources.md) | the public resources, how to access them, and how to reference them |
| [`ontology/`](ontology) | the ontology itself — `tok.ttl` is the Tree of Knowledge, `vocab.ttl` the project's own terms |
| `scripts/check_ontology.py` | parses the ontology and checks the tree hangs together |
| `StuartJohnAtkinson*/` | agent folders, one per topic |

```
pip install pyoxigraph
python scripts/check_ontology.py
```

The first domain to be built is human occupations and activities — miner,
farmer, gatherer, technician — aligned to the government classification codes
and carrying the skills that are shared across jobs. See
[`docs/ontology.md`](docs/ontology.md#the-first-domain-occupations-and-activities).
