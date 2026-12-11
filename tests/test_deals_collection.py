import ast
import contextlib
import html
import io
import json
import re
import unittest
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit


def collector_scope():
    workflow = (Path(__file__).resolve().parents[1] / '.github/workflows/update_games.yml').read_text(encoding='utf-8')
    source = workflow.split('          import requests', 1)[1].split('\n          EOF', 1)[0]
    source = 'import requests' + '\n'.join(line[10:] for line in source.splitlines())
    function = next(node for node in ast.parse(source).body if isinstance(node, ast.FunctionDef) and node.name == 'fetch_steam_deals')
    scope = {'html': html, 'json': json, 're': re, 'HEADERS': {}, 'COOKIES': {},
             'time': SimpleNamespace(time=lambda: 1, sleep=lambda _: None)}
    exec(compile(ast.Module(body=[function], type_ignores=[]), '<deals collector>', 'exec'), scope)
    return scope


class Response:
    status_code = 200

    def __init__(self, payload):
        self.payload = payload
        self.text = json.dumps(payload)

    def json(self):
        return self.payload


def row(app_id, discount=50):
    return f'''<a class="search_result_row" data-ds-appid="{app_id}">
      <div class="search_capsule"><img src="https://example.com/{app_id}/capsule_231x87.jpg"></div>
      <span class="title">Game &amp; {app_id}</span>
      <div class="discount_pct">-{discount}%</div>
      <div class="discount_original_price">¥ 20.00</div>
      <div class="discount_final_price">¥ 10.00</div>
      </a>'''


class DealsCollectionTest(unittest.TestCase):
    def test_paginates_beyond_fifty_and_bounds_optional_requests(self):
        scope = collector_scope()
        requests_seen = []

        def get(url, **kwargs):
            requests_seen.append(url)
            if '/search/results/' in url:
                query = parse_qs(urlsplit(url).query)
                start = int(query['start'][0])
                self.assertEqual(query['category1'], ['998'])
                return Response({'total_count': 125, 'results_html': ''.join(row(i) for i in range(start + 1, min(start + 51, 126)))})
            if '/api/appdetails' in url:
                app_id = parse_qs(urlsplit(url).query)['appids'][0]
                return Response({app_id: {'success': True, 'data': {'screenshots': [{'path_thumbnail': f'https://example.com/ss_{app_id}.600x338.jpg'}]}}})
            if 'GetNumberOfCurrentPlayers' in url:
                return Response({'response': {'result': 1, 'player_count': 10}})
            self.fail(f'Unexpected request: {url}')

        scope['requests'] = SimpleNamespace(get=get)
        scope['fetch_old_data'] = lambda _: [{'id': '125', 'screenshots': ['https://example.com/ss_cached.600x338.jpg']}]
        with contextlib.redirect_stdout(io.StringIO()):
            result = scope['fetch_steam_deals']()
        self.assertEqual(len(result), 125)
        self.assertEqual(len({deal['id'] for deal in result}), 125)
        self.assertEqual(len([url for url in requests_seen if '/search/results/' in url]), 3)
        self.assertEqual(len([url for url in requests_seen if '/api/appdetails' in url]), 100)
        self.assertEqual(len([url for url in requests_seen if 'GetNumberOfCurrentPlayers' in url]), 100)
        self.assertTrue(result[0]['img'].endswith('/1/header.jpg'))
        self.assertIn('capsule_231x87', result[0]['fallbackImg'])
        self.assertEqual(result[0]['name'], 'Game & 1')
        self.assertEqual(result[-1]['screenshots'], ['https://example.com/ss_cached.600x338.jpg'])
        self.assertEqual(result[-1]['peakOnline'], '-')
        self.assertEqual([deal['globalRank'] for deal in result], list(range(1, 126)))


if __name__ == '__main__':
    unittest.main()
