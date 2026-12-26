"""Check that every Python function documents its arguments and its return.

Linters accept private functions without a docstring; this project does not.
The test functions are left out, because their names say what they check, but
not the fixtures and the other helpers of the tests.
"""

import argparse
import ast
from collections.abc import Iterator
import pathlib
import re
import sys

_NOTHING = ("None", "NoReturn")
_TEST_PREFIX = "test_"
_GENERATORS = ("Iterator", "Generator", "Iterable")


def _find_functions(tree: ast.Module) -> Iterator[ast.FunctionDef]:
    """Find the functions of a module, at any depth.

    Args:
        tree: Parsed module.

    Yields:
        Each function, except the ones that are tests.
    """
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and not node.name.startswith(
            _TEST_PREFIX
        ):
            yield node


def _extract_section(docstring: str, name: str) -> str:
    """Extract a section of a docstring.

    Args:
        docstring: Text without indentation.
        name: Title of the section.

    Returns:
        Its content, or an empty text when it is missing.
    """
    found = re.search(
        rf"^{name}:\n((?:    .*\n?|\n)+)", docstring, re.MULTILINE
    )
    return found.group(1) if found else ""


def _list_arguments(function: ast.FunctionDef) -> list[str]:
    """List the arguments that must be documented.

    Args:
        function: Function to check.

    Returns:
        Their names, with the asterisks of the variable ones.
    """
    spec = function.args
    names = [a.arg for a in (*spec.posonlyargs, *spec.args, *spec.kwonlyargs)]
    if spec.vararg:
        names.append(f"*{spec.vararg.arg}")
    if spec.kwarg:
        names.append(f"**{spec.kwarg.arg}")
    return [name for name in names if name not in {"self", "cls"}]


def _find_problems(function: ast.FunctionDef) -> Iterator[str]:
    """Find what the docstring of a function lacks.

    Args:
        function: Function to check.

    Yields:
        One message per problem.
    """
    docstring = ast.get_docstring(function)
    if docstring is None:
        yield "has no docstring"
        return
    documented = _extract_section(docstring, "Args")
    for name in _list_arguments(function):
        if not re.search(
            rf"^    {re.escape(name)}: ", documented, re.MULTILINE
        ):
            yield f"does not document the argument `{name}`"
    decorators = {ast.unparse(d) for d in function.decorator_list}
    returned = ast.unparse(function.returns) if function.returns else "None"
    is_property = any(name.endswith("property") for name in decorators)
    if is_property or returned in _NOTHING:
        return
    titles = ["Returns"]
    if returned.startswith(_GENERATORS):
        titles.append("Yields")
    if not any(_extract_section(docstring, title) for title in titles):
        yield "does not document what it returns"


def main() -> None:
    """Print every problem and fail when there is any."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", nargs="+", type=pathlib.Path)
    count = 0
    for folder in parser.parse_args().folders:
        for path in sorted(folder.rglob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for function in _find_functions(tree):
                for problem in _find_problems(function):
                    count += 1
                    print(
                        f"{path}:{function.lineno}: {function.name} {problem}"
                    )
    if count:
        sys.exit(f"{count} problems in docstrings")


if __name__ == "__main__":
    main()
