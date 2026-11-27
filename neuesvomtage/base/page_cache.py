"""Caches the rendered news pages until the feed data changes.

Every cache key contains a version number. Writing a feed, entry, category or top word sets a new version,
so the next request renders the page again. update_feeds and generate_top_words also set it when they finish,
because QuerySet.update() sends no signals.
"""

import hashlib
import time
from functools import wraps

from django.contrib import messages
from django.core.cache import cache
from django.db.models.signals import post_delete, post_save
from django.http import HttpResponse

VERSION_KEY = "page_cache_version"

# Only a safety net, so the pages of old versions leave Redis. The cache is invalidated by the version.
TIMEOUT = 2 * 60 * 60


def invalidate(**kwargs):
    cache.set(VERSION_KEY, time.time_ns(), timeout=None)


def _key(request):
    version = cache.get_or_set(VERSION_KEY, time.time_ns, timeout=None)
    # The views only read "q", so other parameters must not create new cache entries.
    digest = hashlib.sha256(f"{request.path}\0{request.GET.get('q', '')}".encode()).hexdigest()
    return f"page:{version}:{digest}"


def _cacheable(request):
    # Logged-in users and pending messages (from the quiz) change the page for one visitor only.
    return (
        request.method in ("GET", "HEAD") and not request.user.is_authenticated and not messages.get_messages(request)
    )


def cache_until_feeds_update(view):
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not _cacheable(request):
            return view(request, *args, **kwargs)

        key = _key(request)
        cached = cache.get(key)
        if cached is not None:
            content, content_type = cached
            return HttpResponse(content, content_type=content_type)

        response = view(request, *args, **kwargs)
        if response.status_code == 200:
            if hasattr(response, "render"):
                response.render()
            cache.set(key, (response.content, response["Content-Type"]), TIMEOUT)
        return response

    return wrapped


def connect_signals(models):
    for model in models:
        post_save.connect(invalidate, sender=model, dispatch_uid=f"page_cache_save_{model.__name__}")
        post_delete.connect(invalidate, sender=model, dispatch_uid=f"page_cache_delete_{model.__name__}")
