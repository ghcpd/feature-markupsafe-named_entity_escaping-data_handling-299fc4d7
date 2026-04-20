# Mapping of HTML-special characters to their entity replacements.
# Ampersand must be first to avoid double-escaping entities produced
# by later replacements.  Uses HTML5 standard named entities where
# widely supported (&amp;, &gt;, &lt;, &quot;) and numeric references
# for the single quote which has inconsistent named-entity support.
_ESCAPE_MAP: dict[str, str] = {
    "&": "&amp;",
    ">": "&gt;",
    "<": "&lt;",
    "'": "&#39;",
    '"': "&quot;",
}

# Numeric-only entities for strict XML or legacy HTML compatibility.
_NUMERIC_ESCAPE_MAP: dict[str, str] = {
    "&": "&amp;",
    ">": "&gt;",
    "<": "&lt;",
    "'": "&#39;",
    '"': "&#34;",
}

# Full named entities for HTML5 contexts.
_NAMED_ESCAPE_MAP: dict[str, str] = {
    "&": "&amp;",
    ">": "&gt;",
    "<": "&lt;",
    "'": "&apos;",
    '"': "&quot;",
}


def _make_escape_func(
    escape_map: dict[str, str],
) -> "Callable[[str], str]":
    """Create an escape function from a character-to-entity mapping.

    :param escape_map: Mapping where keys are single characters and
        values are their entity replacements.  The ampersand entry
        **must** come first to prevent double-escaping.
    :return: A function with the same signature as :func:`_escape_inner`.
    """
    items = tuple(escape_map.items())

    def _escape(s: str, /) -> str:
        for char, entity in items:
            s = s.replace(char, entity)
        return s

    return _escape


def _escape_inner(s: str, /) -> str:
    """Replace HTML-special characters in *s* with entity references.

    Replacements are applied in :data:`_ESCAPE_MAP` insertion order
    so that ``&`` is always processed first.
    """
    for char, entity in _ESCAPE_MAP.items():
        s = s.replace(char, entity)
    return s


def _escape_stats(s: str, /) -> dict[str, int]:
    """Return counts of HTML-special characters in *s*.

    Only characters with a non-zero count are included.  Used by
    benchmarking and profiling tools.
    """
    return {char: s.count(char) for char in _ESCAPE_MAP if s.count(char) > 0}
