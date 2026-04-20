"""MarkupSafe benchmark suite.

Benchmarks escape performance across native and speedups implementations,
with optional Markup operation benchmarks and pre-run validation.

Usage::

    python bench.py                  # escape benchmarks only
    python bench.py --operations     # include Markup operation benchmarks
    python bench.py --validate       # validate correctness before benchmarking
    python bench.py --all            # everything
"""

import argparse
import subprocess
import sys

# Test strings for escape benchmarks, as (name, expression) pairs.
# The expression is evaluated in the benchmark subprocess.
ESCAPE_CASES: list[tuple[str, str]] = [
    ("short escape", '"<strong>Hello, World!</strong>"'),
    ("long escape", '"Hello, World!" * 1000'),
    ("short plain", '"Hello, World!"'),
    ("long plain", '"Hello, World!" * 1000'),
    ("long suffix", '"<strong>Hello, World!</strong>" + "x" * 100_000'),
]

# Markup operation benchmarks as (name, statement, setup) triples.
OPERATION_CASES: list[tuple[str, str, str]] = [
    (
        "join small",
        "Markup(', ').join(['<b>a</b>', 'b & c', 'd'])",
        "from markupsafe import Markup",
    ),
    (
        "join large",
        "Markup(', ').join(['item {}'.format(i) for i in range(100)])",
        "from markupsafe import Markup",
    ),
    (
        "format simple",
        "Markup('<em>{}</em>').format('hello & world')",
        "from markupsafe import Markup",
    ),
    (
        "mod format",
        "Markup('<em>%s</em>') % ('foo & bar',)",
        "from markupsafe import Markup",
    ),
    (
        "striptags",
        "Markup('<p>Hello &amp; <em>World</em></p>').striptags()",
        "from markupsafe import Markup",
    ),
]


def _run_pyperf(name: str, setup: str, stmt: str) -> None:
    """Execute a single pyperf timeit benchmark."""
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pyperf",
            "timeit",
            "--name",
            name,
            "-s",
            setup,
            stmt,
        ]
    )


def run_escape_benchmarks() -> None:
    """Benchmark :func:`~markupsafe.escape` with native and speedups."""
    for name, s in ESCAPE_CASES:
        for mod in "native", "speedups":
            _run_pyperf(
                name=f"{name} {mod}",
                setup=(
                    "import markupsafe\n"
                    f"from markupsafe._{mod} import _escape_inner\n"
                    "markupsafe._escape_inner = _escape_inner\n"
                    "from markupsafe import escape\n"
                    f"s = {s}"
                ),
                stmt="escape(s)",
            )


def run_operation_benchmarks() -> None:
    """Benchmark common :class:`~markupsafe.Markup` operations."""
    for name, stmt, setup in OPERATION_CASES:
        _run_pyperf(name=name, setup=setup, stmt=stmt)


# Input expressions used for entity-style comparison benchmarks.
ENTITY_STYLE_CASES: list[tuple[str, str]] = [
    ("short quoted", '"She said \\"hello\\" & waved"'),
    ("long quoted", '"He said \\"goodbye\\" & left" * 500'),
]


def run_entity_style_benchmarks() -> None:
    """Compare escape performance across entity encoding styles.

    Benchmarks the ``default``, ``numeric``, and ``named`` styles
    provided by :func:`~markupsafe.get_escape_func`.
    """
    for name, s in ENTITY_STYLE_CASES:
        for style in "default", "numeric", "named":
            _run_pyperf(
                name=f"{name} {style}",
                setup=(
                    "from markupsafe import get_escape_func\n"
                    f"esc = get_escape_func({style!r})\n"
                    f"s = {s}"
                ),
                stmt="esc(s)",
            )


def validate_escape() -> bool:
    """Verify that :func:`~markupsafe.escape` produces correct output.

    Returns ``True`` if all checks pass, ``False`` otherwise.  Uses
    :func:`~markupsafe.escape_with_info` to also display character
    statistics for each test case.
    """
    test_cases = [
        ("<strong>", "&lt;strong&gt;"),
        ("&", "&amp;"),
        ('"hello"', "&quot;hello&quot;"),
        ("'world'", "&#39;world&#39;"),
        ("plain text", "plain text"),
    ]

    print("Validating escape correctness...")
    all_ok = True

    for input_str, expected in test_cases:
        result = subprocess.run(
            [
                sys.executable,
                "-c",
                (
                    "from markupsafe import escape_with_info\n"
                    f"markup, stats = escape_with_info({input_str!r})\n"
                    "print(str(markup))\n"
                    "print(repr(stats))"
                ),
            ],
            capture_output=True,
            text=True,
        )
        lines = result.stdout.strip().split("\n")
        actual = lines[0] if lines else ""
        stats = lines[1] if len(lines) > 1 else "{}"

        if actual != expected:
            print(f"  FAIL: escape({input_str!r})")
            print(f"    expected: {expected}")
            print(f"    got:      {actual}")
            all_ok = False
        else:
            print(f"  OK: {input_str!r:20s} -> {actual!r:20s} {stats}")

    if all_ok:
        print("All validations passed.\n")
    else:
        print("\nValidation FAILED.\n")

    return all_ok


def main(argv: list[str] | None = None) -> None:
    """Parse arguments and run the selected benchmarks."""
    parser = argparse.ArgumentParser(
        description="Run MarkupSafe performance benchmarks.",
    )
    parser.add_argument(
        "--operations",
        action="store_true",
        help="Include Markup operation benchmarks.",
    )
    parser.add_argument(
        "--validate",
        action="store_true",
        help="Run escape validation before benchmarks.",
    )
    parser.add_argument(
        "--entity-styles",
        action="store_true",
        help="Include entity encoding style comparison benchmarks.",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Run validation, escape, operation, and entity-style benchmarks.",
    )
    args = parser.parse_args(argv)

    if args.all:
        args.validate = True
        args.operations = True
        args.entity_styles = True

    if args.validate:
        if not validate_escape():
            sys.exit(1)

    run_escape_benchmarks()

    if args.operations:
        run_operation_benchmarks()

    if args.entity_styles:
        run_entity_style_benchmarks()


if __name__ == "__main__":
    main()
