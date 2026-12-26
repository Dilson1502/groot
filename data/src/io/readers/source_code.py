"""Read the code of the project, to know what a result depends on.

The dependencies of a module are found in its imports, so nobody has to keep a
list of them.
"""

import ast
import functools
import hashlib
from importlib import metadata
import pathlib
import platform

_PACKAGE = pathlib.Path(__file__).resolve().parents[2]
# Refuse the imports that cannot be followed by reading the code.
_DYNAMIC = ("importlib", "importlib.import_module")
_WITH_DOCSTRING = (
    ast.Module,
    ast.ClassDef,
    ast.FunctionDef,
    ast.AsyncFunctionDef,
)


@functools.cache
def summarize_libraries() -> str:
    """Summarize the version of Python and of every installed library.

    Returns:
        Hexadecimal digest.
    """
    installed = {f"{d.name}=={d.version}" for d in metadata.distributions()}
    parts = [platform.python_version(), platform.machine(), *sorted(installed)]
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()


@functools.cache
def compute_fingerprint(*modules: str, package: pathlib.Path = _PACKAGE) -> str:
    """Summarize the code of some modules and of everything they import.

    Comments, docstrings and format do not count, because they cannot change a
    result. The files that are not code count when a module of their folder
    does.

    Args:
        *modules: Full names of the modules, such as `src.config.settings`.
        package: Folder of the package that has them.

    Returns:
        Hexadecimal digest.
    """
    digest = hashlib.sha256()
    folders = set()
    for name, file in sorted(
        find_dependencies(*modules, package=package).items()
    ):
        digest.update(
            f"{name}\n{_describe_meaning(_read_text(file))}\n".encode()
        )
        folders.add(file.parent)
    for folder in sorted(folders):
        for file in sorted(folder.iterdir()):
            if file.is_file() and file.suffix != ".py":
                digest.update(file.relative_to(package).as_posix().encode())
                digest.update(file.read_bytes().replace(b"\r\n", b"\n"))
    return digest.hexdigest()


def find_dependencies(
    *modules: str, package: pathlib.Path = _PACKAGE
) -> dict[str, pathlib.Path]:
    """Follow the imports of some modules inside the package.

    Args:
        *modules: Full names of the modules.
        package: Folder of the package that has them.

    Returns:
        File of each module, by full name, with the given ones.

    Raises:
        ValueError: If a module does not exist, or if any of them has an import
            that cannot be followed.
    """
    found: dict[str, pathlib.Path] = {}
    pending = list(modules)
    while pending:
        name = pending.pop()
        if name in found:
            continue
        file = _find_file(name, package)
        if file is None:
            raise ValueError(f"There is no module {name}")
        found[name] = file
        # Add the package too: importing a module also runs it.
        if "." in name:
            pending.append(name.rpartition(".")[0])
        for imported in _list_imports(_read_text(file)):
            if imported in _DYNAMIC:
                raise ValueError(f"{name} has imports that cannot be followed")
            if _find_file(imported, package):
                pending.append(imported)
    return found


def _find_file(name: str, package: pathlib.Path) -> pathlib.Path | None:
    """Locate the file of a module.

    Args:
        name: Full name.
        package: Folder of the package.

    Returns:
        Its path, or None when the package does not have it.
    """
    first, *rest = name.split(".")
    if first != package.name:
        return None
    path = package.joinpath(*rest)
    for file in (path / "__init__.py", path.with_suffix(".py")):
        if file.exists():
            return file
    return None


def _read_text(file: pathlib.Path) -> str:
    """Read a module.

    Args:
        file: File of the module.

    Returns:
        Its code.
    """
    return file.read_text(encoding="utf-8")


# Remember the answers: most stages share the same modules, and parsing is what
# takes long.
@functools.cache
def _list_imports(code: str) -> tuple[str, ...]:
    """List what a module imports, also inside its functions.

    Args:
        code: Code of the module.

    Returns:
        Full names. Some may be names inside a module instead of modules.

    Raises:
        ValueError: If it has relative imports, which the style forbids.
    """
    names = []
    for node in ast.walk(ast.parse(code)):
        if isinstance(node, ast.Import):
            names += [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            if node.level or node.module is None:
                raise ValueError("Relative imports are not supported")
            if node.module != "importlib":
                names.append(node.module)
            names += [f"{node.module}.{alias.name}" for alias in node.names]
    return tuple(names)


@functools.cache
def _describe_meaning(code: str) -> str:
    """Describe a module without what cannot change a result.

    Args:
        code: Code of the module.

    Returns:
        Its syntax tree as text, without comments, format or docstrings. The
        docstrings stay when the module reads any of them.
    """
    tree = ast.parse(code)
    if "__doc__" not in code:
        for node in ast.walk(tree):
            if isinstance(node, _WITH_DOCSTRING) and ast.get_docstring(node):
                del node.body[0]
    return ast.dump(tree)
