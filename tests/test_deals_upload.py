import ast
import contextlib
import io
import json
import unittest
from pathlib import Path
from types import SimpleNamespace


def upload_scope(post):
    workflow = (Path(__file__).resolve().parents[1] / '.github/workflows/update_games.yml').read_text(encoding='utf-8')
    source = workflow.split('          import requests', 1)[1].split('\n          EOF', 1)[0]
    source = 'import requests' + '\n'.join(line[10:] for line in source.splitlines())
    function = next(node for node in ast.parse(source).body if isinstance(node, ast.FunctionDef) and node.name == 'post_update')
    scope = {'json': json, 'HEADERS': {}, 'API_BASE': 'example.test',
             'requests': SimpleNamespace(post=post), 'time': SimpleNamespace(sleep=lambda _: None)}
    exec(compile(ast.Module(body=[function], type_ignores=[]), '<upload>', 'exec'), scope)
    return scope


class DealsUploadTest(unittest.TestCase):
    def test_large_catalog_is_compact_utf8_and_lossless(self):
        payload = [{'id': str(i), 'name': '测试游戏', 'img': 'https://example.test/header.jpg'} for i in range(3000)]
        calls = []

        def post(url, **kwargs):
            calls.append((url, kwargs))
            return SimpleNamespace(status_code=200)

        with contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(upload_scope(post)['post_update']('deals.json', payload))
        self.assertEqual(len(calls), 1)
        url, options = calls[0]
        self.assertEqual(url, 'https://example.test/v1/update/steam-daily-free')
        self.assertEqual(options['headers']['filename'], 'deals.json')
        self.assertEqual(options['timeout'], (15, 120))
        self.assertNotIn('json', options)
        self.assertIsInstance(options['data'], bytes)
        self.assertEqual(json.loads(options['data']), payload)
        self.assertLess(len(options['data']), len(json.dumps(payload).encode('utf-8')))

    def test_size_limit_fails_without_repeated_posts(self):
        calls = []

        def post(url, **kwargs):
            calls.append(url)
            return SimpleNamespace(status_code=413, text='Request Entity Too Large')

        with contextlib.redirect_stdout(io.StringIO()), self.assertRaisesRegex(RuntimeError, 'HTTP 413'):
            upload_scope(post)['post_update']('deals.json', [{'id': '1'}])
        self.assertEqual(len(calls), 1)

    def test_transient_errors_retry_without_mutating_payload(self):
        attempts = []

        def post(url, **kwargs):
            attempts.append(kwargs['data'])
            if len(attempts) == 1:
                raise TimeoutError('temporary timeout')
            if len(attempts) == 2:
                return SimpleNamespace(status_code=502, text='Bad Gateway')
            return SimpleNamespace(status_code=200)

        with contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(upload_scope(post)['post_update']('deals.json', [{'id': '1'}]))
        self.assertEqual(len(attempts), 3)
        self.assertEqual(len(set(attempts)), 1)


if __name__ == '__main__':
    unittest.main()
