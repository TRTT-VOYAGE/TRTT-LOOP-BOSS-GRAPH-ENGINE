# Canonical Public Registry Adapter

**Owner:** TRTT-VOYAGE/TRTT-Spider-Graph-Engine  
**Canonical source:** [TheRules — public-spider-web-graph.json](https://github.com/TRTT-VOYAGE/TheRules/blob/main/registry/public-spider-web-graph.json)  
**Adapter:** `scripts/validate_public_registry.py`  
**Mode:** Offline, read-only snapshot validation

## Purpose

This adapter connects the Graph Engine's existing topology contract to the canonical public Spider Web registry without copying that registry into this repository or creating a second source of truth.

TheRules remains the canonical owner of the public registry. This repository owns only the transformation into its bounded graph-topology contract and the local structural validation.

## Run

Obtain the current public JSON snapshot from the canonical source, save it locally, then run:

```sh
python scripts/validate_public_registry.py /path/to/public-spider-web-graph.json
```

The adapter reads the supplied file and writes a compact JSON result to standard output. It does not download the registry, make network calls, read credentials, start subprocesses, or modify files.

## Mapping and safety

- Each public registry repository becomes one topology node, keyed by its GitHub repository ID.
- The Discovery Hub's declared public portfolio listings become `discovers` edges.
- A directory listing is never converted into `depends_on` or `integrates_with`.
- Every edge must originate at the declared Discovery Hub, target a known public node, use the expected directory relationship, and explicitly state `dependency: false`.
- Private or non-public nodes, duplicate identities, unknown endpoints, unexpected relationship types, and dependency claims are rejected.
- The adapter does not invent a hub assignment for unclassified repositories; they receive the neutral `PUBLIC_REPOSITORY` role.
- The registry snapshot remains caller-supplied input. This process does not independently prove source authenticity, freshness, repository existence, visibility, runtime integration, or operational health.

## Validation boundary

A PASS means the supplied snapshot maps cleanly into the Graph Engine's existing offline structural contract. It does not establish a technical dependency graph, live synchronization, production readiness, authorization to execute, or a completed 104-repository private/public reconciliation.
