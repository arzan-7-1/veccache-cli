import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import veccache


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / 'cache.db'

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *args):
        out = io.StringIO()
        err = io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = veccache.main([*args, '--db', str(self.db)])
        return code, out.getvalue(), err.getvalue()

    def test_put_then_get(self):
        code, out, _ = self.run_cli('put', 'hello', '[1, 2, 3]')
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)['dims'], 3)
        code, out, _ = self.run_cli('get', 'hello')
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertEqual(payload['vector'], [1.0, 2.0, 3.0])
        self.assertEqual(payload['hits'], 1)

    def test_get_miss_exits_one(self):
        code, out, err = self.run_cli('get', 'missing')
        self.assertEqual(code, 1)
        self.assertEqual(out, '')
        self.assertIn('cache miss', err)

    def test_bad_vector_exits_two(self):
        code, _, err = self.run_cli('put', 'hello', 'not-json')
        self.assertEqual(code, 2)
        self.assertIn('invalid vector', err)

    def test_stats(self):
        self.run_cli('put', 'hello', '[0.5]')
        code, out, _ = self.run_cli('stats')
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)['entries'], 1)


if __name__ == '__main__':
    unittest.main()
