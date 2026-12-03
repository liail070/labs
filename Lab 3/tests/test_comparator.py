"""Модульные тесты логики сравнения."""

import unittest

from text_compare.comparator import compare_texts, normalize_text


class NormalizeTextTests(unittest.TestCase):
    def test_ignore_case(self):
        self.assertEqual(normalize_text("Hello", True, False), "hello")

    def test_ignore_whitespace(self):
        self.assertEqual(normalize_text("a   b\n c", False, True), "a b c")


class CompareTextsTests(unittest.TestCase):
    def test_equal_texts(self):
        result = compare_texts("one\ntwo", "one\ntwo")
        self.assertTrue(result.equal)
        self.assertEqual(result.added, 0)
        self.assertEqual(result.removed, 0)

    def test_different_lines(self):
        result = compare_texts("one\ntwo", "one\nthree")
        self.assertFalse(result.equal)
        self.assertGreater(result.added, 0)
        self.assertGreater(result.removed, 0)

    def test_ignore_case(self):
        result = compare_texts("HELLO", "hello", ignore_case=True)
        self.assertTrue(result.equal)

    def test_word_mode(self):
        result = compare_texts("red blue", "red green", mode="Пословно")
        self.assertFalse(result.equal)

    def test_character_mode(self):
        result = compare_texts("cat", "car", mode="Посимвольно")
        self.assertFalse(result.equal)


if __name__ == "__main__":
    unittest.main()
