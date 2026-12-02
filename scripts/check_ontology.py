"""Check the ontology files: do they parse, and does the tree hang together?

Run:  python scripts/check_ontology.py
Needs: pip install pyoxigraph

Exits non-zero and prints what is wrong, so it can gate a commit.
"""

import sys
from pathlib import Path

import pyoxigraph

ONTOLOGY_DIR = Path(__file__).resolve().parent.parent / "ontology"

PREFIXES = """
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
"""

# A concept is anything with a skos:notation; the scheme names its top concepts.
CONCEPT = "?c skos:notation ?n ."


def main() -> int:
    files = sorted(ONTOLOGY_DIR.glob("*.ttl"))
    if not files:
        print("no .ttl files in", ONTOLOGY_DIR)
        return 1

    store = pyoxigraph.Store()
    for path in files:
        try:
            with path.open("rb") as handle:
                store.load(handle, format=pyoxigraph.RdfFormat.TURTLE)
        except Exception as exc:
            print(f"FAIL parse {path.name}: {exc}")
            return 1
        print(f"parsed {path.name}")

    problems = []

    # Concepts must hang off something: either a parent, or the scheme's top list.
    query = f"""{PREFIXES}
SELECT ?c WHERE {{
  {CONCEPT}
  FILTER NOT EXISTS {{ ?c skos:broader ?p }}
  FILTER NOT EXISTS {{ ?s skos:hasTopConcept ?c }}
}}"""
    for row in store.query(query):
        problems.append(f"orphan concept, no parent and not a top concept: {row['c']}")

    # A parent must exist in the graph.
    query = f"""{PREFIXES}
SELECT ?c ?p WHERE {{
  ?c skos:broader ?p .
  FILTER NOT EXISTS {{ ?p skos:notation ?pn }}
}}"""
    for row in store.query(query):
        problems.append(f"{row['c']} has parent {row['p']} which is not a concept")

    # No cycles: walk every parent chain.
    query = f"{PREFIXES}\nSELECT ?c ?p WHERE {{ ?c skos:broader ?p . }}"
    parents = {}
    for row in store.query(query):
        parents.setdefault(str(row["c"]), set()).add(str(row["p"]))
    for concept, chain in parents.items():
        seen, node = {concept}, next(iter(chain))
        while node in parents:
            if node in seen:
                problems.append(f"cycle in the tree at {node}")
                break
            seen.add(node)
            node = next(iter(parents[node]))

    if problems:
        print("\n".join(problems))
        return 1

    print(f"OK  {len(store)} triples, tree is well-formed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
