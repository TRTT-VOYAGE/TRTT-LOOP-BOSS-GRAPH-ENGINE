"""Deterministic, offline validation for caller-supplied graph topology."""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping
import heapq
import re
from typing import Any

CONTRACT_VERSION = "1.0.0"
MAX_NODES = 256
MAX_EDGES = 1024

_GRAPH_ID_RE = re.compile(r"^[A-Z0-9][A-Z0-9._:-]{0,63}$")
_NODE_ID_RE = re.compile(r"^[A-Z0-9][A-Z0-9._:-]{0,63}$")
_EDGE_ID_RE = re.compile(r"^[A-Z0-9][A-Z0-9._:-]{0,63}$")
_REPOSITORY_RE = re.compile(r"^TRTT-VOYAGE/[A-Za-z0-9_.-]+$")
_ROLE_RE = re.compile(r"^[A-Z][A-Z0-9_]{1,63}$")

_TOP_LEVEL_KEYS = {"schema_version", "graph_id", "nodes", "edges"}
_NODE_KEYS = {"node_id", "repository", "role"}
_REPOSITORY_KEYS = {"full_name", "repository_id", "visibility"}
_EDGE_KEYS = {"edge_id", "source", "target", "relation"}
_RELATIONS = {"depends_on", "integrates_with", "discovers"}


def _append_once(reasons: list[str], reason: str) -> None:
    if reason not in reasons:
        reasons.append(reason)


def validate_graph(payload: Any) -> dict[str, Any]:
    """Return a stable PASS/BLOCK result without echoing caller-supplied data."""
    reasons: list[str] = []
    if not isinstance(payload, Mapping):
        return {
            "decision": "BLOCK",
            "contract_version": CONTRACT_VERSION,
            "reasons": ["GRAPH_NOT_OBJECT"],
            "topological_order": [],
        }

    if set(payload.keys()) != _TOP_LEVEL_KEYS:
        if set(payload.keys()) - _TOP_LEVEL_KEYS:
            _append_once(reasons, "UNKNOWN_TOP_LEVEL_FIELDS")
        if _TOP_LEVEL_KEYS - set(payload.keys()):
            _append_once(reasons, "MISSING_TOP_LEVEL_FIELDS")

    if payload.get("schema_version") != CONTRACT_VERSION:
        _append_once(reasons, "UNSUPPORTED_SCHEMA_VERSION")
    graph_id = payload.get("graph_id")
    if not isinstance(graph_id, str) or not _GRAPH_ID_RE.fullmatch(graph_id):
        _append_once(reasons, "GRAPH_ID_INVALID")

    nodes = payload.get("nodes")
    edges = payload.get("edges")
    if not isinstance(nodes, list):
        _append_once(reasons, "NODES_NOT_ARRAY")
        nodes = []
    if not isinstance(edges, list):
        _append_once(reasons, "EDGES_NOT_ARRAY")
        edges = []
    if not nodes:
        _append_once(reasons, "NODES_EMPTY")
    if len(nodes) > MAX_NODES:
        _append_once(reasons, "NODE_LIMIT_EXCEEDED")
    if len(edges) > MAX_EDGES:
        _append_once(reasons, "EDGE_LIMIT_EXCEEDED")

    node_ids: set[str] = set()
    repository_names: set[str] = set()
    repository_ids: set[int] = set()
    for node in nodes[:MAX_NODES]:
        if not isinstance(node, Mapping):
            _append_once(reasons, "NODE_NOT_OBJECT")
            continue
        if set(node.keys()) != _NODE_KEYS:
            _append_once(reasons, "NODE_FIELDS_INVALID")
        node_id = node.get("node_id")
        if not isinstance(node_id, str) or not _NODE_ID_RE.fullmatch(node_id):
            _append_once(reasons, "NODE_ID_INVALID")
        elif node_id in node_ids:
            _append_once(reasons, "DUPLICATE_NODE_ID")
        else:
            node_ids.add(node_id)

        role = node.get("role")
        if not isinstance(role, str) or not _ROLE_RE.fullmatch(role):
            _append_once(reasons, "NODE_ROLE_INVALID")

        repository = node.get("repository")
        if not isinstance(repository, Mapping):
            _append_once(reasons, "REPOSITORY_NOT_OBJECT")
            continue
        if set(repository.keys()) != _REPOSITORY_KEYS:
            _append_once(reasons, "REPOSITORY_FIELDS_INVALID")

        full_name = repository.get("full_name")
        if not isinstance(full_name, str) or not _REPOSITORY_RE.fullmatch(full_name):
            _append_once(reasons, "REPOSITORY_NAME_INVALID")
        elif full_name in repository_names:
            _append_once(reasons, "DUPLICATE_REPOSITORY_NAME")
        else:
            repository_names.add(full_name)

        repository_id = repository.get("repository_id")
        if isinstance(repository_id, bool) or not isinstance(repository_id, int) or repository_id <= 0:
            _append_once(reasons, "REPOSITORY_ID_INVALID")
        elif repository_id in repository_ids:
            _append_once(reasons, "DUPLICATE_REPOSITORY_ID")
        else:
            repository_ids.add(repository_id)

        if repository.get("visibility") != "public":
            _append_once(reasons, "REPOSITORY_NOT_PUBLIC")

    edge_ids: set[str] = set()
    edge_keys: set[tuple[str, str, str]] = set()
    dependency_adjacency: dict[str, set[str]] = defaultdict(set)
    dependency_indegree = {node_id: 0 for node_id in node_ids}

    for edge in edges[:MAX_EDGES]:
        if not isinstance(edge, Mapping):
            _append_once(reasons, "EDGE_NOT_OBJECT")
            continue
        if set(edge.keys()) != _EDGE_KEYS:
            _append_once(reasons, "EDGE_FIELDS_INVALID")

        edge_id = edge.get("edge_id")
        if not isinstance(edge_id, str) or not _EDGE_ID_RE.fullmatch(edge_id):
            _append_once(reasons, "EDGE_ID_INVALID")
        elif edge_id in edge_ids:
            _append_once(reasons, "DUPLICATE_EDGE_ID")
        else:
            edge_ids.add(edge_id)

        source = edge.get("source")
        target = edge.get("target")
        relation = edge.get("relation")
        if not isinstance(source, str) or source not in node_ids:
            _append_once(reasons, "EDGE_SOURCE_UNKNOWN")
        if not isinstance(target, str) or target not in node_ids:
            _append_once(reasons, "EDGE_TARGET_UNKNOWN")
        if source == target and isinstance(source, str):
            _append_once(reasons, "SELF_EDGE")
        if not isinstance(relation, str) or relation not in _RELATIONS:
            _append_once(reasons, "EDGE_RELATION_INVALID")

        if isinstance(source, str) and isinstance(target, str) and isinstance(relation, str):
            key = (source, target, relation)
            if key in edge_keys:
                _append_once(reasons, "DUPLICATE_EDGE")
            else:
                edge_keys.add(key)

        # source depends_on target, so target must appear before source.
        if (
            relation == "depends_on"
            and isinstance(source, str)
            and isinstance(target, str)
            and source in node_ids
            and target in node_ids
            and source != target
        ):
            if source not in dependency_adjacency[target]:
                dependency_adjacency[target].add(source)
                dependency_indegree[source] = dependency_indegree.get(source, 0) + 1

    # Kahn's algorithm with a heap gives a stable order independent of input order.
    ready = [node_id for node_id, degree in dependency_indegree.items() if degree == 0]
    heapq.heapify(ready)
    topological_order: list[str] = []
    while ready:
        current = heapq.heappop(ready)
        topological_order.append(current)
        for dependent in sorted(dependency_adjacency[current]):
            dependency_indegree[dependent] -= 1
            if dependency_indegree[dependent] == 0:
                heapq.heappush(ready, dependent)

    if len(topological_order) != len(node_ids):
        _append_once(reasons, "DEPENDENCY_CYCLE")

    passed = not reasons
    return {
        "decision": "PASS" if passed else "BLOCK",
        "contract_version": CONTRACT_VERSION,
        "accepted_graph_id": graph_id if passed else None,
        "reasons": reasons,
        "topological_order": topological_order if passed else [],
    }
