import unittest
from ledger import balance, open_day, post, replay


class Day(unittest.TestCase):
    def setUp(self):
        self.db = open_day()
        self.addCleanup(self.db.close)
        self.rows = list(replay(self.db))

    def test_trace(self):
        self.assertEqual([r[2] for r in self.rows], [120, 105, 85, 81, 76])

    def test_retry(self):
        self.assertEqual(post(self.db, "e2", "shelf", "customer", 15), (105, "retry"))
        self.assertEqual(balance(self.db, "shelf"), 76)

    def test_replay(self):
        self.assertTrue(all(r[1] == "retry" for r in replay(self.db)))
        self.assertEqual(self.db.execute("SELECT count(*) FROM journal").fetchone()[0], 5)

    def test_conflict(self):
        with self.assertRaisesRegex(ValueError, "conflict"):
            post(self.db, "e5", "shelf", "customer", 6)

    def test_limit(self):
        with self.assertRaisesRegex(ValueError, "insufficient"):
            post(self.db, "e6", "shelf", "customer", 77)
        self.assertEqual(post(self.db, "e6", "shelf", "customer", 76)[0], 0)

    def test_invalid(self):
        for qty in (0, -1, 0.5, True):
            with self.assertRaises(ValueError):
                post(self.db, "e6", "shelf", "customer", qty)

    def test_recall(self):
        post(self.db, "r1", "shelf", "quarantine", 76)
        accounts = ("shelf", "quarantine", "customer", "waste", "transit")
        self.assertEqual([balance(self.db, a) for a in accounts], [0, 76, 20, 4, 20])
