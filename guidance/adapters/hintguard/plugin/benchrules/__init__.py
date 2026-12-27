import ast
import re


def _logging(path, text):
    if not path.endswith(".py"):
        return False
    try:
        return any(isinstance(n, ast.Import) and any(a.name == "logging" for a in n.names)
                   or isinstance(n, ast.ImportFrom) and n.module == "logging" for n in ast.walk(ast.parse(text)))
    except SyntaxError:
        return bool(re.search(r"(?m)^\s*(import|from) logging\b", text))


def _shell_logging(root):
    return b".py" in root.text and bool(re.search(rb"(?m)^import logging", root.text))


RULES = {"pip-install": lambda root: bool(re.search(rb"\bpip install\b", root.text)), "stdlib-logging": _shell_logging}
FILE_RULES = {"stdlib-logging": _logging}
