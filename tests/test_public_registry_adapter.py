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
        ],
        "edges": [
            {
                "source": "TRTT-VOYAGE/TRTT-VOYAGE-DISCOVERY-HUB",
                "target": "TRTT-VOYAGE/TRTT-Spider-Graph-Engine",
                "relationship": "public_portfolio_listing",
                "dependency": False,
            }
        ],
    }


class PublicRegistryAdapterTests(unittest.TestCase):
    def test_directory_registry_maps_to_discovery_edges_only(self):
        graph = registry_to_topology(public_registry())
        self.assertEqual(len(graph["nodes"]), 2)
        self.assertEqual(len(graph["edges"]), 1)
        self.assertEqual(graph["edges"][0]["relation"], "discovers")
        self.assertEqual(validate_public_registry(public_registry())["decision"], "PASS")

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
