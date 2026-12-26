"""Check that documentation, comments and functions start with a verb.

Docstrings, JSDoc blocks and comments start with a verb in the imperative
("Return the mean", not "Returns the mean" or "The mean"), and so do the names
of the functions. The accepted verbs are listed here: add the one that is
missing, as long as it is a verb.
"""

import ast
from collections.abc import Iterator
import io
import pathlib
import re
import subprocess
import sys
import tokenize

_VERBS = frozenset(
    re.findall(
        r"\w+",
        """
        accept add adjust aggregate align allow analyze answer apply ask
        assemble assess assume audit average borrow build call change check
        choose classify clean clear close combine compare complete compute
        configure confirm connect control convert coordinate copy correct count
        cover create cut decide decode define delete deliver deploy describe
        detail divide do download draw drop edit encrypt end estimate evaluate
        expect explain express extend extract fail fetch fill find fit fix flag
        follow forecast forget format gather generate get give go group hide
        hold identify ignore imitate import include insert install interpret
        invite join keep know label learn leave let list load locate lock look
        make mark measure mix move name need never normalize note offer open
        order pair parse pick pivot place plan predict prepare press prevent
        print produce project provide publish put query quote rank read
        recognize record refuse reject remember remind remove render repeat
        replace report represent request require restore return reuse round run
        save say score search select send separate serve set share shift shorten
        show shrink shuffle simplify skip solve sort split spread standardize
        start stop store style submit subtract sum summarize swap take tell test
        title train transform translate treat turn use validate wait warn weight
        write
        """,
    )
)
# Accept the names of the functions that answer yes or no.
_PREDICATES = frozenset({"can", "has", "is"})
# Accept the names that a tool or a convention imposes: the entry points, the
# steps of a migration, the builders of HTML and SVG elements, and the method of
# `pathlib.Path` that other outputs imitate.
_FIXED_NAMES = frozenset({"main", "upgrade", "downgrade", "h", "s", "exists"})
# Skip orders for a tool and separators.
_DIRECTIVES = re.compile(
    r"noqa|type:|pylint|shellcheck|eslint|prettier|@ts-|!/|syntax=|-{3}|#{3}"
)
_FILE_TAG = "@fileoverview"
_JS_SUFFIXES = {".js", ".mjs"}
_CODE_SUFFIXES = {
    *_JS_SUFFIXES,
    ".css",
    ".html",
    ".ini",
    ".py",
    ".sh",
    ".sql",
    ".template",
    ".toml",
    ".yml",
}
_CODE_NAMES = {"Dockerfile", ".dockerignore"}
_JS_FUNCTION = re.compile(
    r"^(?:export )?(?:async )?function (\w+)"
    r"|^  (?:static |async )*(?!constructor|get |set )(\w+)\(.*\) \{$"
    r"|^ *const (\w+) = (?:async )?\([^()]*\) =>",
    re.MULTILINE,
)
_SHELL_FUNCTION = re.compile(r"^(\w+)\(\) \{$", re.MULTILINE)
_BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)
_BLOCK_COMMENTS = {
    ".css": _BLOCK_COMMENT,
    ".html": re.compile(r"<!--.*?-->", re.DOTALL),
}

# Hold the line of a text and the text, without the marks of the comment.
_Text = tuple[int, str]


def _read_python_comments(source: str) -> Iterator[_Text]:
    """Read the comments of a Python file, with the lines of each one joined.

    Args:
        source: Content of the file.

    Yields:
        Each comment.
    """
    text = ""
    start = 0
    last = 0
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type != tokenize.COMMENT:
            continue
        line, column = token.start
        content = token.string.lstrip("#").strip()
        stands_alone = not token.line[:column].strip()
        if text and stands_alone and line == last + 1:
            text = f"{text} {content}"
        else:
            if text:
                yield start, text
            start, text = line, content
        # Never join a comment with the one at the end of the line before.
        last = line if stands_alone else 0
    if text:
        yield start, text


def _read_blocks(source: str, pattern: re.Pattern[str]) -> Iterator[_Text]:
    """Read the comments that have a mark at each end.

    Args:
        source: Content of the file.
        pattern: Finds each comment, with its marks.

    Yields:
        Each comment.
    """
    for found in pattern.finditer(source):
        content = re.sub(
            r"^\s*(?:/\*+|<!--|\*(?!/))?[ \t]*", "", found[0], flags=re.M
        )
        content = re.sub(r"\s*(?:\*/|-->)$", "", content).strip()
        yield source.count("\n", 0, found.start()) + 1, content


def _read_line_comments(source: str, mark: str) -> Iterator[_Text]:
    """Read the comments that take whole lines, joined when they are together.

    Args:
        source: Content of the file.
        mark: What starts a comment, such as "#".

    Yields:
        Each comment.
    """
    previous_is_comment = False
    for number, line in enumerate(source.splitlines(), 1):
        content = line.strip()
        is_comment = content.startswith(mark)
        text = content.removeprefix(mark).strip()
        if is_comment and not text.strip(mark):
            # Start again after an empty comment or a line of marks.
            previous_is_comment = False
            continue
        if is_comment and not previous_is_comment:
            yield number, text
        previous_is_comment = is_comment


def _is_fixture(function: ast.FunctionDef) -> bool:
    """Tell whether a function is a pytest fixture, named after its value.

    Args:
        function: Function to check.

    Returns:
        Whether it is.
    """
    names = [ast.unparse(decorator) for decorator in function.decorator_list]
    return any(name.startswith("pytest.fixture") for name in names)


def _is_property(function: ast.FunctionDef) -> bool:
    """Tell whether a function is a property, named after its value.

    Args:
        function: Function to check.

    Returns:
        Whether it is.
    """
    names = [ast.unparse(decorator) for decorator in function.decorator_list]
    return any(name.endswith("property") for name in names)


def _read_python(source: str) -> tuple[list[_Text], list[_Text]]:
    """Read the texts and the functions of a Python file.

    Args:
        source: Content of the file.

    Returns:
        Comments and docstrings, and names of the functions.
    """
    texts = list(_read_python_comments(source))
    names = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Module | ast.ClassDef | ast.FunctionDef):
            line = getattr(node, "lineno", 1)
            texts.append((line, ast.get_docstring(node) or ""))
        if isinstance(node, ast.FunctionDef) and not (
            node.name.startswith(("__", "test_"))
            or _is_fixture(node)
            or _is_property(node)
        ):
            names.append((node.lineno, node.name))
    return texts, names


def _read_javascript(
    source: str, has_messages: bool
) -> tuple[list[_Text], list[_Text]]:
    """Read the texts and the functions of a JavaScript file.

    Args:
        source: Content of the file.
        has_messages: Whether its methods are texts of the page, which are
            named after what they say.

    Returns:
        Comments, and names of the functions.
    """
    texts = [
        *_read_blocks(source, _BLOCK_COMMENT),
        *_read_line_comments(source, "//"),
    ]
    names = []
    for found in _JS_FUNCTION.finditer(source):
        function, method, arrow = found.groups()
        if method and has_messages:
            continue
        line = source.count("\n", 0, found.start()) + 1
        names.append((line, function or method or arrow))
    return texts, names


def _has_code(path: pathlib.Path) -> bool:
    """Tell whether a file is of a kind that this script can read.

    Args:
        path: File to check.

    Returns:
        Whether it is.
    """
    return path.name in _CODE_NAMES or path.suffix in _CODE_SUFFIXES


def _read_file(path: pathlib.Path) -> tuple[list[_Text], list[_Text]]:
    """Read the texts and the functions of a file.

    Args:
        path: File to read.

    Returns:
        Comments and docstrings, and names of the functions. Both are empty for
        the files without code.
    """
    source = path.read_text(encoding="utf-8") if _has_code(path) else ""
    texts: list[_Text] = []
    names: list[_Text] = []
    if path.suffix == ".py":
        texts, names = _read_python(source)
    elif path.suffix in _JS_SUFFIXES:
        texts, names = _read_javascript(source, path.parent.name == "i18n")
    elif path.suffix in _BLOCK_COMMENTS:
        texts = list(_read_blocks(source, _BLOCK_COMMENTS[path.suffix]))
    elif path.suffix == ".sql":
        texts = list(_read_line_comments(source, "--"))
    else:
        texts = list(_read_line_comments(source, "#"))
        names = [
            (source.count("\n", 0, found.start()) + 1, found[1])
            for found in _SHELL_FUNCTION.finditer(source)
        ]
    return texts, names


def _has_verb_first(text: str) -> bool:
    """Tell whether a text starts with one of the accepted verbs.

    Args:
        text: Comment or docstring, without its marks.

    Returns:
        Whether it does. It is also true when there is nothing to check.
    """
    content = text.removeprefix(_FILE_TAG).strip()
    if not content or content.startswith("@") or _DIRECTIVES.match(content):
        return True
    return re.split(r"[^A-Za-z]", content, maxsplit=1)[0].lower() in _VERBS


def _is_named_after_verb(name: str) -> bool:
    """Tell whether the name of a function starts with an accepted word.

    Args:
        name: Name in snake case or in camel case.

    Returns:
        Whether it does.
    """
    if name in _FIXED_NAMES:
        return True
    first = re.match(r"[A-Za-z][a-z0-9]*", name.lstrip("_"))
    return first is not None and first[0].lower() in _VERBS | _PREDICATES


def _find_problems(path: pathlib.Path) -> Iterator[str]:
    """Find the texts and the names of a file that do not start with a verb.

    Args:
        path: File to check.

    Yields:
        One message per problem.
    """
    texts, names = _read_file(path)
    for line, text in texts:
        if not _has_verb_first(text):
            first_line = text.splitlines()[0]
            yield f"{path.as_posix()}:{line}: no verb first: “{first_line}”"
    for line, name in names:
        if not _is_named_after_verb(name):
            yield f"{path.as_posix()}:{line}: no verb first: {name}()"


def _list_files() -> list[pathlib.Path]:
    """List the files that Git tracks or would track.

    Returns:
        Paths relative to the root.
    """
    command = ["git", "ls-files", "--cached", "--others", "--exclude-standard"]
    output = subprocess.run(command, check=True, capture_output=True, text=True)
    paths = (pathlib.Path(line) for line in output.stdout.splitlines())
    return [path for path in paths if path.is_file()]


def main() -> None:
    """Print every problem and fail when there is any."""
    problems = [p for path in _list_files() for p in _find_problems(path)]
    if problems:
        print("\n".join(problems))
        sys.exit(f"{len(problems)} texts or names do not start with a verb")


if __name__ == "__main__":
    main()
