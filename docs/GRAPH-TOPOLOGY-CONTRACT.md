# Graph Topology Contract

**Repository:** TRTT-VOYAGE/TRTT-Spider-Graph-Engine  
**Repository ID:** 1492814947  
**Hub role:** Graph Topology Lead (GRAPH_TOPOLOGY_LEAD)  
**Parent authorization:** TRTT-GUP-SPIDER-WEB-MASTER-001 — TheRules PR #238  
**Contract version:** 1.0.0  
**Status:** Offline structural validator; no runtime integration.

## Purpose

Define a closed, deterministic representation of graph nodes and directed relationships for the TRTT Spider Web program. The contract is deliberately local: it validates a caller-supplied graph without fetching repositories or creating a second canonical repository registry.

## Envelope

The graph contains:
- A contract version and stable graph ID.
- A bounded list of nodes, each with a stable node ID, a repository identity tuple and a role key.
- A bounded list of edges, each with a stable edge ID, source node, target node and relation.

Only public TRTT-VOYAGE repository identities are accepted by the structural contract. Repository names, numeric IDs and visibility are caller-supplied assertions; this validator does not independently verify them.

## Relationship semantics

- **depends_on:** directed dependency edge. If A depends on B, B must appear before A in the topological order. These edges must form a directed acyclic graph (DAG).
- **integrates_with:** directed integration relationship. It is not included in dependency-cycle detection.
- **discovers:** directed discovery/navigation relationship. It is not included in dependency-cycle detection.

Unknown endpoints, self-edges, duplicate node/repository identities, duplicate edge identities and duplicate relationship triples are rejected. The dependency order is produced using Kahn's algorithm with a lexical priority queue, making the result deterministic for the same graph.

## Limits and failure behavior

- Maximum 256 nodes.
- Maximum 1,024 edges.
- At least one node is required.
- Unknown fields are rejected at every object boundary.
- A malformed graph returns BLOCK with stable reason codes.
- Caller values are not echoed in failure output.
- A dependency cycle blocks the graph; no partial topological order is returned.

## Trust and ownership boundaries

- No network calls, GitHub API calls, credential reads, subprocesses, filesystem writes or repository mutations.
- No repository allowlist, canonical fleet registry, GUP planner or scheduler is introduced.
- Discovery Hub remains the owner of the canonical public repository registry, GUP Core Contract and planner.
- PASS means structural validation only. It does not prove repository existence, public visibility, provenance, freshness, authorization, live integration, runtime readiness or permission to execute.
- This contract does not claim physical GPU access or measured parallel execution.

## Validation

From the repository root:

~~~sh
python -m compileall -q graph_topology tests
python -m unittest discover -s tests -v
python -m json.tool schemas/graph-topology.schema.json
~~~

The test suite covers valid graphs, deterministic output, input-order independence, unknown/missing fields, duplicate identities, public-visibility assertion, invalid repository ID types, unknown endpoints, self-edges, duplicate edges, invalid relations, dependency cycles, size limits and closed schema structure.
