import tempfile
import unittest
from pathlib import Path

import veccache


class EdgeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.conn = veccache.connect(Path(self.tmp.name) / 'cache.db')

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def test_empty_text_rejected(self):
        with self.assertRaises(ValueError):
            veccache.put_vector(self.conn, '', [1.0])

    def test_boolean_vector_rejected(self):
        with self.assertRaises(ValueError):
            veccache.put_vector(self.conn, 'text', [True])

    def test_parse_vector_rejects_nan(self):
        with self.assertRaises(ValueError):
            veccache.parse_vector('[NaN]')


if __name__ == '__main__':
    unittest.main()
