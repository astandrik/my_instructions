import unittest

from retry import should_retry


class RetryTest(unittest.TestCase):
    def test_retry_contract(self):
        for status in (200, 400, 429, 500, 503):
            with self.subTest(status=status):
                self.assertFalse(should_retry(status, 0))
                self.assertEqual(should_retry(status, 2), status in (429, 503))
