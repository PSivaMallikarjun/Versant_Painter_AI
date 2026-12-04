import tempfile
import unittest
from pathlib import Path

from painter_agent import load_colors, recommend_palettes


class PainterAgentTests(unittest.TestCase):
    def test_loads_dataset_with_unquoted_rgb_commas(self):
        colors = load_colors()
        self.assertEqual(len(colors), 40)
        self.assertEqual(colors[0].rgb, (0, 0, 139))
        self.assertEqual(colors[0].hex, "#00008B")

    def test_supports_a_standard_quoted_rgb_csv_row(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            dataset = Path(temp_dir) / "colors.csv"
            dataset.write_text(
                "color_id,color_name,description,rgb,hex,sheen,suitability\n"
                '1,Ocean,"A blue.", "(12, 34, 56)",#0C2238,matte,interior wall\n',
                encoding="utf-8",
            )
            colors = load_colors(dataset)
        self.assertEqual(colors[0].rgb, (12, 34, 56))

    def test_recommendations_use_selected_color_and_create_three_concepts(self):
        colors = load_colors()
        concepts = recommend_palettes(
            colors,
            preferred_colors=["Deep Blue", "Sky Blue"],
            style="Calm & restorative",
            space="Home office",
            surface="interior wall",
            finish="satin",
            natural_light="Low",
        )
        self.assertEqual(len(concepts), 3)
        self.assertEqual(concepts[0].main.name, "Deep Blue")
        self.assertEqual(concepts[0].finish, "satin")
        self.assertNotEqual(concepts[0].main.name, concepts[0].accent.name)
        self.assertIn("low-light", concepts[0].reason)

    def test_exterior_recommendations_match_the_selected_surface(self):
        colors = load_colors()
        concepts = recommend_palettes(
            colors,
            preferred_colors=[],
            style="Warm & welcoming",
            space="Exterior facade",
            surface="exterior wall",
            finish="matte",
            natural_light="Bright",
        )
        self.assertTrue(all("exterior wall" in concept.main.suitability for concept in concepts))


if __name__ == "__main__":
    unittest.main()
