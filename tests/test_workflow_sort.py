import ast
import unittest
from pathlib import Path


class WorkflowSortTest(unittest.TestCase):
    def test_upcoming_stays_last_even_with_smaller_manual_order(self):
        workflow = (Path(__file__).resolve().parents[1] / ".github/workflows/update_games.yml").read_text(encoding="utf-8")
        source = workflow.split("          import requests", 1)[1].split("\n          EOF", 1)[0]
        source = "import requests" + "\n".join(line[10:] for line in source.splitlines())
        tree = ast.parse(source)
        function = next(node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name == "sort_output_items")
        scope = {}
        exec(compile(ast.Module(body=[function], type_ignores=[]), "<workflow sort>", "exec"), scope)
        result = scope["sort_output_items"]([
            {"zh_title": "Upcoming", "is_upcoming": True, "sort_order": 1},
            {"zh_title": "Active default"},
            {"zh_title": "Active sorted", "sort_order": 0},
        ])
        self.assertEqual([item["zh_title"] for item in result], ["Active sorted", "Active default", "Upcoming"])

    def test_orders_game_then_dlc_then_upcoming_by_soonest_deadline(self):
        workflow = (Path(__file__).resolve().parents[1] / ".github/workflows/update_games.yml").read_text(encoding="utf-8")
        source = workflow.split("          import requests", 1)[1].split("\n          EOF", 1)[0]
        source = "import requests" + "\n".join(line[10:] for line in source.splitlines())
        tree = ast.parse(source)
        function = next(node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name == "sort_output_items")
        scope = {}
        exec(compile(ast.Module(body=[function], type_ignores=[]), "<workflow sort>", "exec"), scope)
        result = scope["sort_output_items"]([
            {"zh_title": "Upcoming", "is_upcoming": True, "start_date": "2026-12-19T16:00:00Z"},
            {"zh_title": "DLC Late", "is_dlc": True, "end_date": "2027-01-05T00:00:00Z"},
            {"zh_title": "Game Late", "end_date": "2027-01-03T00:00:00Z"},
            {"zh_title": "DLC Soon", "is_dlc": True, "end_date": "2026-12-25T00:00:00Z"},
            {"zh_title": "Game No Date", "end_date": "限免进行中"},
            {"zh_title": "Game Soon", "end_date": "2026-12-19T16:00:00Z"},
        ])
        self.assertEqual(
            [item["zh_title"] for item in result],
            ["Game Soon", "Game Late", "Game No Date", "DLC Soon", "DLC Late", "Upcoming"],
        )


    def test_legacy_epic_record_and_new_record_share_aliases(self):
        workflow = (Path(__file__).resolve().parents[1] / ".github/workflows/update_games.yml").read_text(encoding="utf-8")
        source = workflow.split("          import requests", 1)[1].split("\n          EOF", 1)[0]
        source = "import requests" + "\n".join(line[10:] for line in source.splitlines())
        tree = ast.parse(source)
        functions = [
            node for node in ast.walk(tree)
            if isinstance(node, ast.FunctionDef) and node.name in {"item_identity", "item_aliases"}
        ]
        scope = {}
        exec(compile(ast.Module(body=functions, type_ignores=[]), "<workflow identity>", "exec"), scope)
        old_record = {"epic_slug": "sea-of-stars-sunset-edition-c9cf97"}
        new_record = {
            "epic_slug": "sea-of-stars-sunset-edition-c9cf97",
            "epic_offer_key": "epic:holidaysale-mysterygame9-2026",
        }
        self.assertTrue(scope["item_aliases"](old_record) & scope["item_aliases"](new_record))
    def test_revealed_holiday_game_replaces_placeholder_by_offer_key(self):
        workflow = (Path(__file__).resolve().parents[1] / ".github/workflows/update_games.yml").read_text(encoding="utf-8")
        source = workflow.split("          import requests", 1)[1].split("\n          EOF", 1)[0]
        source = "import requests" + "\n".join(line[10:] for line in source.splitlines())
        tree = ast.parse(source)
        function = next(node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name == "item_identity")
        scope = {}
        exec(compile(ast.Module(body=[function], type_ignores=[]), "<workflow identity>", "exec"), scope)
        placeholder = {'epic_offer_key': 'epic:holidaysale-mysterygame10-2026', 'zh_title': 'Epic 圣诞神秘游戏 10（待揭晓）'}
        revealed = {'epic_offer_key': 'epic:holidaysale-mysterygame10-2026', 'epic_slug': 'revealed-game-slug', 'zh_title': 'Revealed Game'}
        self.assertEqual(scope['item_identity'](placeholder), scope['item_identity'](revealed))

if __name__ == "__main__":
    unittest.main()
