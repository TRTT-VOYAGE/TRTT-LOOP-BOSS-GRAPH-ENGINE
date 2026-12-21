import unittest

from scripts.validate_public_registry import (
    RegistryInputError,
    registry_to_topology,
    validate_public_registry,
)


def public_registry():
    return {
        "hub_roles": {"discovery": "TRTT-VOYAGE/TRTT-VOYAGE-DISCOVERY-HUB"},
        "nodes": [
            {
                "id": "TRTT-VOYAGE/TRTT-VOYAGE-DISCOVERY-HUB",
                "github_repository_id": 1001,
                "visibility": "public",
                "hub": "discovery",
            },
            {
                "id": "TRTT-VOYAGE/TRTT-Spider-Graph-Engine",
                "github_repository_id": 1002,
                "visibility": "public",
                "hub": None,
            },
            {
                "id": "TRTT-VOYAGE/TRTT-Spider-Agent-Engine",
                "github_repository_id": 1003,
                "visibility": "public",
                "hub": "agent_operations",
            },
        ],
        "edges": [
            {
                "source": "TRTT-VOYAGE/TRTT-VOYAGE-DISCOVERY-HUB",
                "target": "TRTT-VOYAGE/TRTT-Spider-Graph-Engine",
                "relationship": "public_portfolio_listing",
                "dependency": False,
            },
            {
                "source": "TRTT-VOYAGE/TRTT-VOYAGE-DISCOVERY-HUB",
                "target": "TRTT-VOYAGE/TRTT-Spider-Agent-Engine",
                "relationship": "public_portfolio_listing",
                "dependency": False,
            },
        ],
    }


class PublicRegistryAdapterTests(unittest.TestCase):
    def test_directory_registry_maps_to_discovery_edges_only(self):
        graph = registry_to_topology(public_registry())
        self.assertEqual(len(graph["nodes"]), 3)
        self.assertEqual(len(graph["edges"]), 2)
        self.assertTrue(all(edge["relation"] == "discovers" for edge in graph["edges"]))
        self.assertEqual(validate_public_registry(public_registry())["decision"], "PASS")

    def test_registry_array_order_does_not_change_topology(self):
        original = public_registry()
        reordered = public_registry()
        reordered["nodes"].reverse()
        reordered["edges"].reverse()
        self.assertEqual(registry_to_topology(original), registry_to_topology(reordered))

    def test_canonical_edge_ids_follow_sorted_endpoints(self):
        graph = registry_to_topology(public_registry())
        self.assertEqual(
            graph["edges"],
            sorted(
                graph["edges"],
                key=lambda edge: (edge["source"], edge["target"], edge["relation"]),
            ),
        )
        self.assertEqual([edge["edge_id"] for edge in graph["edges"]], ["E0001", "E0002"])

    def test_private_repository_is_rejected(self):
        registry = public_registry()
        registry["nodes"][1]["visibility"] = "private"
        with self.assertRaisesRegex(RegistryInputError, "NON_PUBLIC_NODE_REJECTED"):
            registry_to_topology(registry)

    def test_dependency_claim_is_rejected(self):
        registry = public_registry()
        registry["edges"][0]["dependency"] = True
        with self.assertRaisesRegex(RegistryInputError, "DIRECTORY_EDGE_MUST_NOT_CLAIM_DEPENDENCY"):
            registry_to_topology(registry)

    def test_non_directory_relationship_is_rejected(self):
        registry = public_registry()
        registry["edges"][0]["relationship"] = "technical_dependency"
        with self.assertRaisesRegex(RegistryInputError, "UNSUPPORTED_REGISTRY_RELATIONSHIP"):
            registry_to_topology(registry)

    def test_edge_must_originate_at_discovery_hub(self):
        registry = public_registry()
        registry["edges"][0]["source"] = "TRTT-VOYAGE/TRTT-Spider-Graph-Engine"
        with self.assertRaisesRegex(RegistryInputError, "DIRECTORY_EDGE_SOURCE_NOT_DISCOVERY_HUB"):
            registry_to_topology(registry)

    def test_unknown_edge_endpoint_is_rejected(self):
        registry = public_registry()
        registry["edges"][0]["target"] = "TRTT-VOYAGE/UNKNOWN"
        with self.assertRaisesRegex(RegistryInputError, "REGISTRY_EDGE_ENDPOINT_UNKNOWN"):
            registry_to_topology(registry)

    def test_non_string_edge_endpoint_is_rejected_without_crashing(self):
        registry = public_registry()
        registry["edges"][0]["source"] = ["unexpected"]
        with self.assertRaisesRegex(RegistryInputError, "REGISTRY_EDGE_ENDPOINT_UNKNOWN"):
            registry_to_topology(registry)


if __name__ == "__main__":
    unittest.main()
