import unittest
from app.geo_agent import locate
from app.nlp_agent import analyze_emergency_report
from app.rag_agent import retrieve_guidance
from app.vision_agent import decode_image


class AgentTests(unittest.TestCase):
    def test_nlp(self):
        result = analyze_emergency_report("Flooding in Hyderabad. Families need rescue.")
        self.assertEqual(result["disaster_type"], "Flood")
        self.assertEqual(result["urgency"], "High")

    def test_geo(self):
        self.assertEqual(locate("Flood in Vizag")["locations"][0]["name"], "Visakhapatnam")
        self.assertEqual(locate("Unknown hamlet")["status"], "not_found")

    def test_rag(self):
        result = retrieve_guidance("flood rescue", "Flood")
        self.assertTrue(result["sources"])
        self.assertIn("[1]", result["answer"])
        self.assertFalse(retrieve_guidance("unknown", "Unknown")["sources"])

    def test_invalid_image(self):
        with self.assertRaises(ValueError):
            decode_image("not an image")


if __name__ == "__main__":
    unittest.main()
