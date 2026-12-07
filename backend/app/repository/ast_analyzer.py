
import ast
from pathlib import Path


def analyze_python_file(file_path: str) -> dict:
    """
    Analyze a Python file and extract its classes,
    methods, functions, and parameters.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    if path.suffix.lower() != ".py":
        raise ValueError("The provided file is not a Python file")

    source_code = path.read_text(encoding="utf-8")

    try:
        tree = ast.parse(source_code)
    except SyntaxError as error:
        raise ValueError(
            f"Invalid Python syntax in {file_path}: {error}"
        ) from error

    classes = []
    functions = []

    def get_function_info(node):
        return {
            "name": node.name,
            "parameters": [
                argument.arg for argument in node.args.args
            ],
            "line_number": node.lineno,
        }

    for node in tree.body:

        # Extract classes
        if isinstance(node, ast.ClassDef):

            class_info = {
                "name": node.name,
                "line_number": node.lineno,
                "methods": [],
            }

            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    class_info["methods"].append(
                        get_function_info(item)
                    )

            classes.append(class_info)

        # Extract top-level functions
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions.append(get_function_info(node))

    return {
        "file": path.name,
        "classes": classes,
        "functions": functions,
    }
