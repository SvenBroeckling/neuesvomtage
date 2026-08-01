import re

from django import template
from django.utils.html import conditional_escape, format_html
from django.utils.safestring import mark_safe

register = template.Library()


@register.filter(name="chunks")
def chunks(iterable, chunk_size):
    if not hasattr(iterable, "__iter__"):
        # can't use "return" and "yield" in the same function
        yield iterable
    else:
        i = 0
        chunk = []
        for item in iterable:
            chunk.append(item)
            i += 1
            if not i % chunk_size:
                yield chunk
                chunk = []
        if chunk:
            # some items will remain which haven't been yielded yet,
            # unless len(iterable) is divisible by chunk_size
            yield chunk


@register.simple_tag
def entry_list(feed, q=None, limit=7):
    """
    Returns the last entries of a feed. These are filtered by q if q is not None
    """
    entries = feed.entry_set.all()
    if q is not None:
        entries = entries.filter(title__icontains=q)
    return entries.order_by("-created_at")[:limit]


@register.filter
def strip_schema_from_url(url):
    return url.split("://")[-1].replace("www.", "").strip("/")


def _highlight_entry_title(value, query=None, top_words=()):
    """Highlight search and top-word matches without trusting feed content."""
    terms = []
    if query:
        terms.append((str(query), "search-accent", False))

    for word in top_words or ():
        word = str(word)
        if word:
            terms.append((word, "top-word-accent", True))

    if not terms:
        return conditional_escape(value)

    patterns = []
    for index, (term, _class_name, whole_word) in enumerate(terms):
        pattern = re.escape(term)
        if whole_word:
            pattern = rf"(?<!\w){pattern}(?!\w)"
        patterns.append(rf"(?P<term_{index}>{pattern})")
    matches = re.compile("|".join(patterns), re.IGNORECASE)

    parts = []
    cursor = 0
    for match in matches.finditer(str(value)):
        parts.append(str(conditional_escape(str(value)[cursor : match.start()])))
        term_index = int(match.lastgroup.removeprefix("term_"))
        parts.append(
            str(
                format_html(
                    '<span class="{}">{}</span>',
                    terms[term_index][1],
                    match.group(),
                )
            )
        )
        cursor = match.end()
    parts.append(str(conditional_escape(str(value)[cursor:])))
    return mark_safe("".join(parts))


@register.simple_tag
def highlight_entry_title(value, query=None, top_words=None):
    return _highlight_entry_title(value, query, top_words)


@register.filter
def highlight_search(value, query):
    return _highlight_entry_title(value, query)
