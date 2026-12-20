import os
import unittest
from unittest.mock import Mock, patch

from app import twitter_scraper as search


@patch.object(search.requests, "get")
class StockSearchTests(unittest.TestCase):
    @patch.dict(os.environ, {"BLIPBIRD_API_KEY": "test-new"})
    @patch.object(search, "TWITTER_API_KEY", "test-old")
    def test_opt_in_filters_and_stops_on_repeated_cursor(self, get):
        page = Mock(status_code=200)
        page.json.side_effect = [
            {"tweets": [{"text": "stock target #daily"}, {"text": "weather"}],
             "has_next_page": True, "next_cursor": "next"},
            {"tweets": [{"text": "earnings @desk"}],
             "has_next_page": True, "next_cursor": "next"},
        ]
        get.return_value = page
        results = search.fetch_tweets("ABC OR XYZ", provider="blipbird")
        self.assertEqual(results, ["stock target", "earnings"])
        first, second = get.call_args_list
        self.assertEqual(first.args[0], "https://api.blipbird.com/twitter/tweet/advanced_search")
        self.assertEqual(first.kwargs["headers"], {"X-API-Key": "test-new"})
        self.assertFalse(first.kwargs["allow_redirects"])
        params = first.kwargs["params"]
        self.assertEqual(set(params), {"query", "queryType"})
        self.assertRegex(params["query"], r"^\(ABC OR XYZ\) since:\d{4}-\d{2}-\d{2}$")
        self.assertEqual(second.kwargs["params"]["cursor"], "next")

    @patch.dict(os.environ, {"BLIPBIRD_API_KEY": "test-new"})
    @patch.object(search, "TWITTER_API_KEY", "test-old")
    def test_existing_caller_keeps_old_key(self, get):
        get.return_value = Mock(status_code=200)
        get.return_value.json.return_value = {"tweets": []}
        self.assertEqual(search.fetch_tweets("ABC"), [])
        self.assertEqual(get.call_args.args[0], search.BASE_URL)
        self.assertEqual(get.call_args.kwargs["headers"], {"X-API-Key": "test-old"})

    @patch.dict(os.environ, {}, clear=True)
    def test_missing_key_and_failed_page_do_not_look_like_zero_mentions(self, get):
        with self.assertRaises(ValueError):
            search.fetch_tweets("ABC", provider="blipbird")
        get.assert_not_called()
        os.environ["BLIPBIRD_API_KEY"] = "test-new"
        get.return_value = Mock(status_code=429)
        with self.assertRaisesRegex(RuntimeError, "HTTP 429"):
            search.fetch_tweets("ABC", provider="blipbird")
        get.assert_called_once()
