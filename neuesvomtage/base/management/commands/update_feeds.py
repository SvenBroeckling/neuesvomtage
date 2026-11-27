import datetime
from concurrent.futures import ThreadPoolExecutor

from django.core.management.base import BaseCommand
from django.db import connection

from base import page_cache
from base.models import Entry, Feed


def _update(feed):
    try:
        feed.update()
    finally:
        # Every worker thread opens its own database connection; close it so it is not left idle.
        connection.close()


class Command(BaseCommand):
    help = "Updates all Feeds"

    def handle(self, *args, **options):
        # Fetching feeds waits on the network, so threads are enough. Threads also avoid the multiprocessing
        # start method, which is forkserver since Python 3.14 and would need a separate Django setup per worker.
        with ThreadPoolExecutor(max_workers=20) as executor:
            list(executor.map(_update, Feed.objects.all()))

        Entry.objects.filter(fetched_at__lte=datetime.datetime.now() - datetime.timedelta(days=60)).delete()
        # Feed.update() also uses QuerySet.update(), which sends no signal.
        page_cache.invalidate()
