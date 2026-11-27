"""
This file demonstrates writing tests using the unittest module. These will pass
when you run "manage.py test".

Replace this with more appropriate tests for your application.
"""

from unittest import mock

from cachalot.api import cachalot_disabled
from django.core.cache import cache
from django.core.management import call_command
from django.db import OperationalError, connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from base.models import Category, Entry, Feed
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
            '&lt;<span class="search-accent">News</span>&gt; daily <span class="search-accent">NEWS</span>',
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


@override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
class PageCacheTests(TestCase):
    def setUp(self):
        # Switch cachalot off, so the query counts below only show the page cache. CACHALOT_ENABLED would not
        # work here: cachalot reads it once at startup and ignores override_settings.
        self.enterContext(cachalot_disabled())
        cache.clear()
        category = Category.objects.create(name="News")
        self.feed = Feed.objects.create(category=category, title="A", url="https://a.example/feed")
        Entry.objects.create(feed=self.feed, title="First headline", url="https://a.example/1")

    def test_second_request_is_served_from_the_cache(self):
        self.client.get(reverse("index"))

        with self.assertNumQueries(0):
            response = self.client.get(reverse("index"))

        self.assertContains(response, "First headline")

    def test_new_entry_invalidates_the_cache(self):
        self.client.get(reverse("index"))
        Entry.objects.create(feed=self.feed, title="Second headline", url="https://a.example/2")

        self.assertContains(self.client.get(reverse("index")), "Second headline")

    def test_update_feeds_invalidates_the_cache(self):
        self.client.get(reverse("index"))

        with mock.patch.object(Feed, "update", autospec=True):
            call_command("update_feeds")

        with CaptureQueriesContext(connection) as queries:
            self.client.get(reverse("index"))

        self.assertGreater(len(queries), 0)

    def test_search_queries_are_cached_separately(self):
        self.client.get(reverse("index"))

        response = self.client.get(reverse("index"), {"q": "nothing matches"})

        self.assertNotContains(response, "First headline")
