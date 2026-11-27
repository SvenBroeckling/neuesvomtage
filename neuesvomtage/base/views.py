#!/usr/bin/env python
from django.db import DatabaseError, connection
from django.http import HttpResponse, HttpResponseRedirect
from django.utils.decorators import method_decorator
from django.views import View
from django.views.generic import TemplateView

from base.models import Feed, TopWord
from base.page_cache import cache_until_feeds_update


@method_decorator(cache_until_feeds_update, name="dispatch")
class IndexView(TemplateView):
    template_name = "base/index.html"

    def get_context_data(self, **kwargs):
        feeds = Feed.objects.all()

        q = self.request.GET.get("q", None)
        if q is not None:
            feeds = feeds.filter(entry__title__icontains=q)

        feeds = feeds.feeds_with_entries().order_by("-category__sort", "-sort")
        top_words = TopWord.objects.all()

        context = super().get_context_data(**kwargs)
        context.update(
            {
                "q": q,
                "feed_list": feeds,
                "top_words": top_words,
                "top_word_values": list(top_words.top_10().values_list("word", flat=True)),
            }
        )
        return context


@method_decorator(cache_until_feeds_update, name="dispatch")
class XhrFeedOlderNewsView(TemplateView):
    template_name = "base/xhr_feed_older_news.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["feed"] = Feed.objects.get(id=kwargs["feed_id"])
        context["q"] = self.request.GET.get("q", None)
        context["top_word_values"] = list(TopWord.objects.top_10().values_list("word", flat=True))
        return context


def healthz(request):
    """Cheap liveness check for the container healthcheck: no template, one database round trip."""
    try:
        connection.ensure_connection()
    except DatabaseError:
        return HttpResponse("database unavailable", status=503, content_type="text/plain")
    return HttpResponse("ok", content_type="text/plain")
