"""
This file demonstrates writing tests using the unittest module. These will pass
when you run "manage.py test".

Replace this with more appropriate tests for your application.
"""

from unittest import mock

from django.core.management import call_command
from django.db import OperationalError
from django.test import TestCase
from django.urls import reverse

from base.models import Category, Feed
from base.templatetags.base_extras import highlight_entry_title, highlight_search


class SimpleTest(TestCase):
    def test_basic_addition(self):
        """
        Tests that 1 + 1 always equals 2.
        """
        self.assertEqual(1 + 1, 2)


class HighlightSearchTests(TestCase):
    def test_highlights_case_insensitive_matches_and_escapes_feed_titles(self):
        result = highlight_search("<News> daily NEWS", "news")

        self.assertEqual(
            str(result),
            '&lt;<span class="search-accent">News</span>&gt; daily '
            '<span class="search-accent">NEWS</span>',
        )

    def test_returns_text_unchanged_without_search_query(self):
        self.assertEqual(highlight_search("Daily news", ""), "Daily news")

    def test_highlights_top_words_only_as_whole_words(self):
        result = highlight_entry_title("Climate change is climatically relevant", None, ["climate"])

        self.assertEqual(
            str(result),
            '<span class="top-word-accent">Climate</span> change is climatically relevant',
        )

    def test_search_highlight_takes_precedence_over_top_word_highlight(self):
        result = highlight_entry_title("News roundup", "news", ["news"])

        self.assertEqual(str(result), '<span class="search-accent">News</span> roundup')


class HealthzTests(TestCase):
    def test_returns_ok_when_database_is_reachable(self):
        response = self.client.get(reverse("healthz"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"ok")

    def test_returns_503_when_database_is_unreachable(self):
        with mock.patch("base.views.connection.ensure_connection", side_effect=OperationalError):
            response = self.client.get(reverse("healthz"))

        self.assertEqual(response.status_code, 503)


class UpdateFeedsCommandTests(TestCase):
    def test_updates_every_feed(self):
        category = Category.objects.create(name="News")
        Feed.objects.create(category=category, title="A", url="https://a.example/feed")
        Feed.objects.create(category=category, title="B", url="https://b.example/feed")

        with mock.patch.object(Feed, "update", autospec=True) as update:
            call_command("update_feeds")

        self.assertCountEqual([call.args[0].title for call in update.call_args_list], ["A", "B"])

