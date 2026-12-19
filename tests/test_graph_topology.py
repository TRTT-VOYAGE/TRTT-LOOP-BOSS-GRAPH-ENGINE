import json
import unittest
from pathlib import Path

from graph_topology.contract import CONTRACT_VERSION, validate_graph


def valid_graph():
    return {
        "schema_version": CONTRACT_VERSION,
        "graph_id": "GUP-GRAPH-001",
        "nodes": [
            {
                "node_id": "NODE-A",
                "repository": {
                    "full_name": "TRTT-VOYAGE/TRTT-Spider-Agent-Engine",
                    "repository_id": 1492811942,
                    "visibility": "public",
                },
                "role": "AGENT_OPERATIONS_LEAD",
            },
            {
                "node_id": "NODE-B",
                "repository": {
                    "full_name": "TRTT-VOYAGE/TRTT-Spider-GitHub-Insights",
                    "repository_id": 1492815704,
                    "visibility": "public",
                },
                "role": "GITHUB_EVIDENCE_ANALYST",
            },
            {
                "node_id": "NODE-C",
                "repository": {
                    "full_name": "TRTT-VOYAGE/TRTT-Spider-Graph-Engine",
                    "repository_id": 1492814947,
                    "visibility": "public",
                },
                "role": "GRAPH_TOPOLOGY_LEAD",
            },
        ],
        "edges": [
            {"edge_id": "EDGE-AB", "source": "NODE-A", "target": "NODE-B", "relation": "depends_on"},
            {"edge_id": "EDGE-BC", "source": "NODE-B", "target": "NODE-C", "relation": "depends_on"},
        ],
    }


class GraphTopologyContractTests(unittest.TestCase):
    def test_valid_graph_passes_with_prerequisites_first(self):
        result = validate_graph(valid_graph())
        self.assertEqual(result["decision"], "PASS")
        self.assertEqual(result["accepted_graph_id"], "GUP-GRAPH-001")
        self.assertEqual(result["topological_order"], ["NODE-C", "NODE-B", "NODE-A"])

    def test_result_is_deterministic(self):
        payload = valid_graph()
        self.assertEqual(validate_graph(payload), validate_graph(payload))

    def test_node_input_order_does_not_change_topological_order(self):
        payload = valid_graph()
        payload["nodes"].reverse()
        result = validate_graph(payload)
        self.assertEqual(result["decision"], "PASS")
        self.assertEqual(result["topological_order"], ["NODE-C", "NODE-B", "NODE-A"])

    def test_unknown_top_level_field_blocks_without_echo(self):
        payload = valid_graph()
        payload["private_note"] = "do-not-echo"
        result = validate_graph(payload)
        self.assertEqual(result["decision"], "BLOCK")
        self.assertIn("UNKNOWN_TOP_LEVEL_FIELDS", result["reasons"])
        self.assertNotIn("do-not-echo", str(result))

    def test_missing_top_level_field_blocks(self):
        payload = valid_graph()
        del payload["edges"]
        self.assertIn("MISSING_TOP_LEVEL_FIELDS", validate_graph(payload)["reasons"])

    def test_non_object_graph_blocks(self):
        self.assertEqual(validate_graph("private-value")["reasons"], ["GRAPH_NOT_OBJECT"])

    def test_duplicate_node_id_blocks(self):
        payload = valid_graph()
        payload["nodes"][1]["node_id"] = payload["nodes"][0]["node_id"]
        self.assertIn("DUPLICATE_NODE_ID", validate_graph(payload)["reasons"])

    def test_duplicate_repository_identity_blocks(self):
        payload = valid_graph()
        payload["nodes"][1]["repository"]["repository_id"] = payload["nodes"][0]["repository"]["repository_id"]
        self.assertIn("DUPLICATE_REPOSITORY_ID", validate_graph(payload)["reasons"])

    def test_private_repository_blocks(self):
        payload = valid_graph()
        payload["nodes"][0]["repository"]["visibility"] = "private"
        self.assertIn("REPOSITORY_NOT_PUBLIC", validate_graph(payload)["reasons"])

    def test_boolean_repository_id_is_not_an_integer(self):
        payload = valid_graph()
        payload["nodes"][0]["repository"]["repository_id"] = True
        self.assertIn("REPOSITORY_ID_INVALID", validate_graph(payload)["reasons"])

    def test_unknown_edge_endpoint_blocks(self):
        payload = valid_graph()
        payload["edges"][0]["target"] = "MISSING-NODE"
        self.assertIn("EDGE_TARGET_UNKNOWN", validate_graph(payload)["reasons"])

    def test_self_edge_blocks(self):
        payload = valid_graph()
        payload["edges"][0]["target"] = payload["edges"][0]["source"]
        self.assertIn("SELF_EDGE", validate_graph(payload)["reasons"])

    def test_duplicate_edge_blocks(self):
        payload = valid_graph()
        payload["edges"].append(dict(payload["edges"][0], edge_id="EDGE-DUPLICATE"))
        self.assertIn("DUPLICATE_EDGE", validate_graph(payload)["reasons"])

    def test_invalid_relation_blocks(self):
        payload = valid_graph()
        payload["edges"][0]["relation"] = "writes_to"
        self.assertIn("EDGE_RELATION_INVALID", validate_graph(payload)["reasons"])


    def test_non_string_relation_blocks_without_crashing(self):
        payload = valid_graph()
        payload["edges"][0]["relation"] = ["depends_on"]
        result = validate_graph(payload)
        self.assertEqual(result["decision"], "BLOCK")
        self.assertIn("EDGE_RELATION_INVALID", result["reasons"])

    def test_dependency_cycle_blocks(self):
        payload = valid_graph()
        payload["edges"].append({
            "edge_id": "EDGE-CA",
            "source": "NODE-C",
            "target": "NODE-A",
            "relation": "depends_on",
        })
        result = validate_graph(payload)
        self.assertEqual(result["decision"], "BLOCK")
        self.assertIn("DEPENDENCY_CYCLE", result["reasons"])
        self.assertEqual(result["topological_order"], [])

    def test_node_limit_blocks(self):
        payload = valid_graph()
        payload["nodes"] = payload["nodes"] * 86
        self.assertIn("NODE_LIMIT_EXCEEDED", validate_graph(payload)["reasons"])

    def test_schema_is_closed_and_matches_contract_limits(self):
        schema_path = Path(__file__).resolve().parents[1] / "schemas" / "graph-topology.schema.json"
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        self.assertFalse(schema["additionalProperties"])
        self.assertEqual(schema["properties"]["nodes"]["maxItems"], 256)
        self.assertEqual(schema["properties"]["edges"]["maxItems"], 1024)
        self.assertFalse(schema["properties"]["nodes"]["items"]["additionalProperties"])


if __name__ == "__main__":
    unittest.main()
