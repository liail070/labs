"""Unit tests for local patent search and user settings."""

import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path

from services.patent_api import PatentAPI
import storage.settings as settings_storage


class PatentAPITests(unittest.TestCase):
    def setUp(self):
        self.api = PatentAPI()
        self.api._cache = self.api._load_local()
        self.api.last_source = "local"

    def test_search_finds_title_keyword(self):
        results = self.api.search("battery")
        self.assertTrue(results)
        self.assertTrue(any("battery" in item.title.casefold() for item in results))

    def test_search_respects_country(self):
        results = self.api.search("robot", country="US")
        self.assertTrue(all(item.country == "US" for item in results))

    def test_search_empty_query_returns_empty_list(self):
        self.assertEqual(self.api.search("   "), [])

    def test_lookup_by_number(self):
        self.assertIsNotNone(self.api.get_by_number("DEMO-0001"))
        self.assertIsNone(self.api.get_by_number("UNKNOWN"))

    @patch("services.patent_api.requests.Session.get", side_effect=__import__("requests").ConnectionError("offline"))
    def test_local_fallback_is_available(self, _mock_get):
        api = PatentAPI()
        records = api.all_patents()
        self.assertGreater(len(records), 0)
        self.assertEqual(api.last_source, "local")


class SettingsTests(unittest.TestCase):
    def test_user_settings_are_saved_separately(self):
        with TemporaryDirectory() as directory:
            original_path = settings_storage.SETTINGS_FILE
            settings_storage.SETTINGS_FILE = Path(directory) / "settings.json"
            try:
                settings_storage.update_setting(101, "country", "US")
                settings_storage.update_setting(202, "results_per_page", 10)
                self.assertEqual(settings_storage.get_settings(101)["country"], "US")
                self.assertEqual(settings_storage.get_settings(101)["results_per_page"], 5)
                self.assertEqual(settings_storage.get_settings(202)["country"], "")
                self.assertEqual(settings_storage.get_settings(202)["results_per_page"], 10)
            finally:
                settings_storage.SETTINGS_FILE = original_path


if __name__ == "__main__":
    unittest.main()
