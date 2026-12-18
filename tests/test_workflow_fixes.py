import ast
import contextlib
import io
import json
import re
import unittest
from pathlib import Path
from types import SimpleNamespace


def load_workflow_functions(*names):
    workflow = (Path(__file__).resolve().parents[1] / ".github/workflows/update_games.yml").read_text(encoding="utf-8")
    source = workflow.split("          import requests", 1)[1].split("\n          EOF", 1)[0]
    source = "import requests" + "\n".join(line[10:] for line in source.splitlines())
    tree = ast.parse(source)
    selected = [node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name in names]
    scope = {
        "html": __import__("html"),
        "json": json,
        "re": re,
        "HEADERS": {},
        "COOKIES": {},
        "BLACKLIST": set(),
        "FORCED_ADD": {},
        "time": SimpleNamespace(time=lambda: 1, sleep=lambda _: None),
    }
    exec(compile(ast.Module(body=selected, type_ignores=[]), "<workflow fixes>", "exec"), scope)
    return scope


class WorkflowFixesTest(unittest.TestCase):
    def test_is_epic_free_game_accepts_holiday_vaulted_others(self):
        scope = load_workflow_functions("is_epic_free_game")
        fn = scope["is_epic_free_game"]
        self.assertTrue(fn({"offerType": "BASE_GAME"}))
        self.assertTrue(fn({
            "offerType": "OTHERS",
            "categories": [{"path": "freegames/vaulted"}, {"path": "games"}],
        }))
        self.assertFalse(fn({
            "offerType": "OTHERS",
            "categories": [{"path": "addons"}, {"path": "games"}],
        }))
        self.assertFalse(fn({"offerType": "ADD_ON", "categories": [{"path": "games"}]}))

    def test_verify_steam_app_falls_back_to_us_and_preserves_platform_and_type(self):
        scope = load_workflow_functions("verify_steam_app", "parse_date_smart")
        scope["FORCED_ADD"] = {
            "5665770": {"type": "100_off", "end_date": "2026-12-30T07:59:00Z", "name": "3on3 Pack", "original_price": ""},
            "9999999": {"type": "100_off", "end_date": "", "name": "Fallback Item", "original_price": "¥18"},
        }

        def get(url, **kwargs):
            if "appids=5665770" in url and "cc=CN" in url:
                return SimpleNamespace(status_code=200, json=lambda: {"5665770": {"success": False}})
            if "appids=5665770" in url and "cc=US" in url:
                return SimpleNamespace(status_code=200, json=lambda: {
                    "5665770": {
                        "success": True,
                        "data": {
                            "type": "dlc",
                            "name": "3on3 US",
                            "short_description": "Pack",
                            "header_image": "https://example.test/5665770.jpg",
                        },
                    }
                })
            return SimpleNamespace(status_code=200, json=lambda: {"9999999": {"success": False}})

        scope["requests"] = SimpleNamespace(get=get)
        res_us = scope["verify_steam_app"]("5665770")
        self.assertEqual(res_us["status"], "valid")
        self.assertEqual(res_us["details"]["platform"], "Steam")
        self.assertEqual(res_us["details"]["type"], "100_off")

        res_fallback = scope["verify_steam_app"]("9999999")
        self.assertEqual(res_fallback["status"], "valid")
        self.assertEqual(res_fallback["details"]["platform"], "Steam")
        self.assertEqual(res_fallback["details"]["type"], "100_off")
        self.assertEqual(res_fallback["details"]["original_price"], "¥18")

    def test_fetch_steam_deals_stops_early_on_consecutive_failures(self):
        scope = load_workflow_functions("fetch_steam_deals")
        calls = []

        def get(url, **kwargs):
            calls.append(url)
            if "featuredcategories" in url:
                return SimpleNamespace(
                    status_code=200,
                    raise_for_status=lambda: None,
                    json=lambda: {"specials": {"items": [{"id": 10, "name": "Test", "discount_percent": 50, "original_price": 2000, "final_price": 1000}]}},
                )
            if "/api/appdetails" in url:
                return SimpleNamespace(status_code=200, json=lambda: {"10": {"success": True, "data": {"screenshots": [{"path_thumbnail": "https://example.test/ss_1.600x338.jpg"}]}}})
            if "GetNumberOfCurrentPlayers" in url:
                return SimpleNamespace(status_code=200, json=lambda: {"response": {"result": 1, "player_count": 5}})
            return SimpleNamespace(status_code=503, text="Service Unavailable")

        scope["requests"] = SimpleNamespace(get=get)
        scope["fetch_old_data"] = lambda _: []
        with contextlib.redirect_stdout(io.StringIO()):
            deals = scope["fetch_steam_deals"]()
        search_calls = [u for u in calls if "/search/results/" in u]
        self.assertEqual(len(search_calls), 5)
        self.assertEqual(len(deals), 1)


if __name__ == "__main__":
    unittest.main()
