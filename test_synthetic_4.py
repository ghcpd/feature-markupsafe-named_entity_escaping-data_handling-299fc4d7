"""Synthetic test for verifying double-quote escape entity format."""

from markupsafe import Markup
from markupsafe import escape


def test_double_quote_numeric_entity():
    """The escape function must produce numeric entity &#34; for double quotes."""
    result = escape('"hello"')
    assert result == Markup("&#34;hello&#34;"), (
        f"Expected numeric entity &#34; for double quotes, got: {result!r}"
    )
