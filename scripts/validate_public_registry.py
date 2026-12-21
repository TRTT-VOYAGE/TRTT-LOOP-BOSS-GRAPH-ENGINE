"""Adapt the canonical public Spider Web registry into the offline topology contract.

The adapter reads a caller-supplied JSON snapshot. It performs no network access,
credential reads, subprocesses, or filesystem writes.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from graph_topology.contract import CONTRACT_VERSION, validate_graph

CANONICAL_REGISTRY_URL = (
    "https://github.com/TRTT-VOYAGE/TheRules/blob/main/"
    "registry/public-spider-web-graph.json"
)


class RegistryInputError(ValueError):
    """Raised when the supplied canonical registry snapshot is out of contract."""


def registry_to_topology(registry: Any) -> dict[str, Any]:
    """Convert a public directory snapshot without inventing technical dependencies."""
    if not isinstance(registry, dict):
        raise RegistryInputError("REGISTRY_NOT_OBJECT")
    nodes = registry.get("nodes")
    edges = registry.get("edges")
    hub_roles = registry.get("hub_roles")
    if not isinstance(nodes, list) or not isinstance(edges, list):
        raise RegistryInputError("REGISTRY_NODES_OR_EDGES_INVALID")
    if not isinstance(hub_roles, dict):
        raise RegistryInputError("REGISTRY_HUB_ROLES_INVALID")

    discovery_name = hub_roles.get("discovery")
    if not isinstance(discovery_name, str):
        raise RegistryInputError("DISCOVERY_HUB_NOT_DECLARED")

    node_ids: dict[str, str] = {}
    topology_nodes: list[dict[str, Any]] = []
    for item in nodes:
        if not isinstance(item, dict):
            raise RegistryInputError("REGISTRY_NODE_INVALID")
        full_name = item.get("id")
        repository_id = item.get("github_repository_id")
        if not isinstance(full_name, str):
            raise RegistryInputError("REGISTRY_REPOSITORY_NAME_INVALID")
        if isinstance(repository_id, bool) or not isinstance(repository_id, int) or repository_id <= 0:
            raise RegistryInputError("REGISTRY_REPOSITORY_ID_INVALID")
        if item.get("visibility") != "public":
            raise RegistryInputError("NON_PUBLIC_NODE_REJECTED")
        node_id = f"N{repository_id}"
        if full_name in node_ids or node_id in node_ids.values():
            raise RegistryInputError("DUPLICATE_REPOSITORY_IDENTITY")
        node_ids[full_name] = node_id
        hub = item.get("hub")
        role = f"HUB_{hub.upper()}" if isinstance(hub, str) and hub else "PUBLIC_REPOSITORY"
        topology_nodes.append({
            "node_id": node_id,
            "repository": {
                "full_name": full_name,
                "repository_id": repository_id,
                "visibility": "public",
            },
            "role": role,
        })

    if discovery_name not in node_ids:
        raise RegistryInputError("DISCOVERY_HUB_NODE_MISSING")

    topology_edges: list[dict[str, str]] = []
    for item in edges:
        if not isinstance(item, dict):
            raise RegistryInputError("REGISTRY_EDGE_INVALID")
        source = item.get("source")
        target = item.get("target")
        if (
            not isinstance(source, str)
            or not isinstance(target, str)
            or source not in node_ids
            or target not in node_ids
        ):
            raise RegistryInputError("REGISTRY_EDGE_ENDPOINT_UNKNOWN")
        if item.get("relationship") != "public_portfolio_listing":
            raise RegistryInputError("UNSUPPORTED_REGISTRY_RELATIONSHIP")
        if item.get("dependency") is not False:
            raise RegistryInputError("DIRECTORY_EDGE_MUST_NOT_CLAIM_DEPENDENCY")
        if source != discovery_name:
            raise RegistryInputError("DIRECTORY_EDGE_SOURCE_NOT_DISCOVERY_HUB")
        topology_edges.append({
            "edge_id": "",
            "source": node_ids[source],
            "target": node_ids[target],
            "relation": "discovers",
        })

    # Registry array order is not semantic. Canonicalize both collections so
    # equivalent snapshots always produce byte-for-byte equivalent topology.
    topology_nodes.sort(key=lambda node: node["node_id"])
    topology_edges.sort(
        key=lambda edge: (edge["source"], edge["target"], edge["relation"])
    )
    for index, edge in enumerate(topology_edges, start=1):
        edge["edge_id"] = f"E{index:04d}"

    return {
        "schema_version": CONTRACT_VERSION,
        "graph_id": "TRTT-PUBLIC-SPIDER-WEB",
        "nodes": topology_nodes,
        "edges": topology_edges,
    }


def validate_public_registry(registry: Any) -> dict[str, Any]:
    """Return structural validation output and counts, without echoing registry data."""
    topology = registry_to_topology(registry)
    result = validate_graph(topology)
    return {
        "decision": result["decision"],
        "contract_version": result["contract_version"],
        "reasons": result["reasons"],
        "node_count": len(topology["nodes"]),
        "edge_count": len(topology["edges"]),
        "technical_dependency_count": 0,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate a downloaded public Spider Web registry snapshot offline."
    )
    parser.add_argument("registry_json", type=Path, help="Path to the supplied registry JSON snapshot")
    args = parser.parse_args()
    try:
        registry = json.loads(args.registry_json.read_text(encoding="utf-8"))
        result = validate_public_registry(registry)
    except (OSError, json.JSONDecodeError, RegistryInputError) as exc:
        code = str(exc) if isinstance(exc, RegistryInputError) else "REGISTRY_FILE_UNREADABLE_OR_INVALID_JSON"
        print(json.dumps({"decision": "BLOCK", "reasons": [code]}, sort_keys=True))
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0 if result["decision"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
