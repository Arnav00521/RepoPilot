import ast
import os
import tokenize

FUNCTION_NODES = (ast.FunctionDef, ast.AsyncFunctionDef)
# Function and class definitions only ever appear in the bodies of these
# nodes, so the traversal never needs to descend into expressions.
BODY_NODES = (ast.stmt, ast.excepthandler, ast.match_case)


def get_function_details(code):
    """Return one record per function or method in `code`, in source order.

    Finds async functions, methods of nested classes, functions nested inside
    other functions, and definitions inside if/try/with/for/while/match blocks.
    Raises SyntaxError if `code` cannot be parsed.
    """
    tree = ast.parse(code)
    # Split on "\n" only, which is how ast numbers lines. str.splitlines() also
    # breaks on form feeds, the U+2028 line separator and others, shifting every
    # later function's source. analyze_file() reads with universal newlines, so
    # "\r\n" and "\r" have already become "\n" here.
    lines = code.split("\n")
    functions = []

    # An explicit stack rather than recursion: each `elif` is an ast.If nested
    # inside the previous one, so a long elif chain would exceed Python's
    # recursion limit even though the code is barely indented.
    stack = [(tree, "", None)]  # (node, qualname prefix, enclosing class qualname)
    while stack:
        node, prefix, class_name = stack.pop()
        for child in ast.iter_child_nodes(node):
            if not isinstance(child, BODY_NODES):
                continue
            if isinstance(child, ast.ClassDef):
                qualname = prefix + child.name
                stack.append((child, qualname + ".", qualname))
            elif isinstance(child, FUNCTION_NODES):
                qualname = prefix + child.name
                functions.append(_function_record(child, qualname, class_name, lines))
                stack.append((child, qualname + ".<locals>.", None))
            else:
                # if/for/while/with/try/match blocks don't change the qualname.
                stack.append((child, prefix, class_name))

    # The stack visits nodes out of order; no two definitions start on the same line.
    functions.sort(key=lambda record: record["lineno"])
    return functions


def _function_record(node, qualname, class_name, lines):
    # Since Python 3.8 node.lineno is the `def` line; include the decorators.
    start = min([node.lineno] + [decorator.lineno for decorator in node.decorator_list])
    signature = f"({ast.unparse(node.args)})"
    if node.returns is not None:
        signature += f" -> {ast.unparse(node.returns)}"
    return {
        "name": node.name,
        "qualname": qualname,
        "class": class_name,
        "is_async": isinstance(node, ast.AsyncFunctionDef),
        "signature": signature,
        "lineno": start,
        "end_lineno": node.end_lineno,
        "source": "\n".join(lines[start - 1:node.end_lineno]),
    }


def analyze_file(file_path):
    """Extract function details from one Python file.

    Always returns {"functions": [...], "error": ...}. On success "functions" is
    the list from get_function_details() and "error" is None. On failure
    "functions" is empty and "error" describes the problem, so one unreadable
    or unparsable file never stops a directory scan.
    """
    try:
        # Decode the way Python itself does: honour a UTF-8 BOM or a
        # "# -*- coding: ... -*-" declaration, otherwise UTF-8. Plain open()
        # uses the locale encoding instead (cp1252 on most Windows setups).
        with tokenize.open(file_path) as file:
            code = file.read()
        return {"functions": get_function_details(code), "error": None}
    except SyntaxError as error:
        # Also covers IndentationError/TabError, null bytes, and invalid
        # encoding declarations (tokenize.open() reports those as SyntaxError).
        return _error_result(error, error.msg, error.lineno, error.offset)
    except (OSError, UnicodeDecodeError, LookupError, RecursionError, MemoryError) as error:
        # OSError: PermissionError, FileNotFoundError, etc.
        # LookupError: a coding declaration naming a non-text codec (e.g. rot13).
        # RecursionError/MemoryError: ast.parse() on extremely deeply nested code.
        return _error_result(error, str(error))


def _error_result(error, message, lineno=None, offset=None):
    return {
        "functions": [],
        "error": {
            "type": type(error).__name__,
            "message": message,
            "lineno": lineno,
            "offset": offset,
        },
    }


def analyze_directory(directory_path):
    results={}
    for root,dirs,files in os.walk(directory_path):
        for filename in files:
            if(filename.endswith('.py')):
                file_path=os.path.join(root,filename)
                results[file_path]=analyze_file(file_path)
    return results


if __name__ == "__main__":
    code = """
def add(a, b):
    return a + b

def subtract(a, b):
    return a - b
"""

    result = analyze_directory("tests")    
    print(result)