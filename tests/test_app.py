import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import diagnose, best_markets, weather_advice, KNOWLEDGE_BASE, ADVICE_TEMPLATES

class TestAgroScan(unittest.TestCase):
    def test_cassava_mosaic_top_match(self):
        r = diagnose("cassava", "yellow green pattern, curled leaves, stunted, mottled small leaves")
        self.assertTrue(r)
        self.assertEqual(r[0].condition.name, "Cassava Mosaic Disease")
        self.assertGreater(r[0].confidence, 0.5)
        self.assertTrue(r[0].condition.treatment)

    def test_crop_filter_and_no_match(self):
        # Armyworm symptoms asked under tomato should not return maize pest.
        r = diagnose("tomato", "caterpillar frass holes in leaves")
        self.assertTrue(all(d.condition.crop == "tomato" for d in r))
        self.assertEqual(diagnose("cassava", "everything looks fine today"), [])

    def test_ranking_more_matches_higher(self):
        weak = diagnose("maize", "caterpillar")
        strong = diagnose("maize", "caterpillar, frass, holes in leaves, ragged leaves, eaten leaves")
        self.assertEqual(strong[0].condition.name, "Fall Armyworm")
        self.assertGreater(strong[0].confidence, weak[0].confidence)
        self.assertLessEqual(strong[0].confidence, 0.95)

    def test_best_market_net_of_transport(self):
        transport = {"Mile 12 (Lagos)": 6500, "Bodija (Ibadan)": 1800,
                     "Onitsha Main": 9000, "Ariaria (Aba)": 8500}
        opts = best_markets("garri", 20, transport)
        self.assertEqual(opts[0].market, "Mile 12 (Lagos)")  # 62000-6500=55500
        self.assertEqual(opts[0].net_per_bag, 55500)
        self.assertEqual(opts[0].total_net, 55500 * 20)
        # With very expensive Lagos transport, Bodija wins.
        transport["Mile 12 (Lagos)"] = 15000
        self.assertEqual(best_markets("garri", 20, transport)[0].market, "Bodija (Ibadan)")

    def test_best_market_errors(self):
        with self.assertRaises(ValueError):
            best_markets("quinoa", 5, {})
        with self.assertRaises(ValueError):
            best_markets("garri", 0, {})

    def test_weather_rules(self):
        heavy = " ".join(weather_advice(40, 29, "tomato")).lower()
        self.assertIn("drainage", heavy)
        self.assertIn("fungal", heavy)
        dry_hot = " ".join(weather_advice(0, 38, "maize")).lower()
        self.assertIn("irrigate", dry_hot)
        self.assertIn("heat", dry_hot)
        with self.assertRaises(ValueError):
            weather_advice(-1, 30)

    def test_knowledge_base_and_templates(self):
        crops = {c.crop for c in KNOWLEDGE_BASE}
        self.assertTrue({"cassava", "maize", "tomato", "yam", "rice", "cocoa"} <= crops)
        for sev in ("high", "medium", "low"):
            self.assertEqual(set(ADVICE_TEMPLATES[sev]), {"pidgin", "yoruba", "hausa", "igbo"})
        d = diagnose("cocoa", "black pod, rotten pod, mummified pod")[0]
        self.assertEqual(d.condition.name, "Cocoa Black Pod")
        self.assertIn("serious", d.advice("pidgin"))

if __name__ == "__main__":
    unittest.main()
