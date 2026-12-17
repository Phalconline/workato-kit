"""lib/tokens.py: a token is named by its kind; its text never comes back.

The samples are put together at run time, so this file holds nothing the scan would report.
"""

import unittest

from lib import tokens

SAMPLES = {
    "GitHub token": "gh" + "p_" + "a" * 36,
    "AWS access key": "AKIA" + "ABCDEFGHIJKLMNOP",
    "private key": "-----BEGIN RSA " + "PRIVATE KEY-----",
    "API key (sk-)": "sk" + "-" + "c" * 40,
}


class KindsTests(unittest.TestCase):
    def test_each_shape_is_named_by_its_kind(self):
        for kind, sample in SAMPLES.items():
            with self.subTest(kind=kind):
                self.assertEqual(tokens.kinds(f"value: {sample}"), [kind])

    def test_two_shapes_in_one_line_are_both_named(self):
        line = SAMPLES["GitHub token"] + " and " + SAMPLES["AWS access key"]
        self.assertEqual(set(tokens.kinds(line)), {"GitHub token", "AWS access key"})

    def test_plain_words_about_tokens_are_no_token(self):
        self.assertEqual(tokens.kinds("The token is kept in the connection, never in a file."), [])

    def test_every_kind_has_a_pattern_with_a_name(self):
        self.assertTrue(all(kind and pattern.pattern for kind, pattern in tokens.PATTERNS.items()))


if __name__ == "__main__":
    unittest.main()
