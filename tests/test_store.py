import tempfile
import unittest
from pathlib import Path

import veccache


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / 'cache.db'
        self.conn = veccache.connect(self.db)

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def test_text_key_is_stable(self):
        self.assertEqual(veccache.text_key('hello'), veccache.text_key('hello'))
        self.assertNotEqual(veccache.text_key('hello'), veccache.text_key('hello '))

    def test_round_trip(self):
        meta = veccache.put_vector(self.conn, 'hello', [0.1, 0.2, 0.3])
        self.assertEqual(meta['dims'], 3)
        hit = veccache.get_vector(self.conn, 'hello')
        self.assertIsNotNone(hit)
        self.assertEqual(hit['vector'], [0.1, 0.2, 0.3])
        self.assertEqual(hit['hits'], 1)

    def test_miss(self):
        self.assertIsNone(veccache.get_vector(self.conn, 'missing'))

    def test_upsert_replaces_vector(self):
        veccache.put_vector(self.conn, 'same', [1, 2])
        veccache.put_vector(self.conn, 'same', [3, 4, 5])
        hit = veccache.get_vector(self.conn, 'same')
        self.assertEqual(hit['vector'], [3.0, 4.0, 5.0])
        self.assertEqual(veccache.cache_stats(self.conn)['entries'], 1)

    def test_rejects_bad_vector(self):
        with self.assertRaises(ValueError):
            veccache.put_vector(self.conn, 'bad', ['nope'])
        with self.assertRaises(ValueError):
            veccache.put_vector(self.conn, 'empty', [])

    def test_stats_track_hits(self):
        veccache.put_vector(self.conn, 'a', [1.0])
        veccache.get_vector(self.conn, 'a')
        veccache.get_vector(self.conn, 'a')
        stats = veccache.cache_stats(self.conn)
        self.assertEqual(stats['entries'], 1)
        self.assertEqual(stats['hits'], 2)
        self.assertEqual(stats['max_dims'], 1)


if __name__ == '__main__':
    unittest.main()
