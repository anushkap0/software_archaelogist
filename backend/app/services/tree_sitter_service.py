from pathlib import Path
import tree_sitter_cpp, tree_sitter_java, tree_sitter_javascript, tree_sitter_python, tree_sitter_typescript
from tree_sitter import Language, Parser

def _parser(fn):
    return Parser(Language(fn()))

PY, JS = _parser(tree_sitter_python.language), _parser(tree_sitter_javascript.language)
TS, TSX = _parser(tree_sitter_typescript.language_typescript), _parser(tree_sitter_typescript.language_tsx)
JAVA, CPP = _parser(tree_sitter_java.language), _parser(tree_sitter_cpp.language)

def parser_for(path):
    ext = Path(path).suffix.lower()
    return {".py": PY, ".ts": TS, ".tsx": TSX, ".java": JAVA}.get(ext) or (
        JS if ext in {".js", ".jsx", ".mjs"} else CPP if ext in {".cpp", ".cc", ".cxx", ".hpp", ".h"} else None)

def extract_imports(path: str, source: bytes) -> list[str]:
    """Static import specifiers only; dynamic/computed imports are not detected."""
    parser = parser_for(path)
    if not parser:
        return []
    text = lambda n: n.text.decode("utf-8", "replace")
    found, stack = [], [parser.parse(source).root_node]
    while stack:
        n = stack.pop()
        stack.extend(n.children)
        if parser is PY:
            names = [text(c.child_by_field_name("name") or c) for c in n.children_by_field_name("name")]
            if n.type == "import_statement":
                found += names
            elif n.type == "import_from_statement":
                module = text(n.child_by_field_name("module_name"))
                found += [f"{module}:{x}" for x in names or ["*"]]
        elif parser is JAVA and n.type == "import_declaration":
            found.append(text(n).removeprefix("import").strip(" ;"))
        elif parser is CPP and n.type == "preproc_include":
            target = n.child_by_field_name("path")
            if target is not None and target.type == "string_literal":
                found.append(text(target).strip('"'))
        elif parser in (JS, TS, TSX):
            src = None
            if n.type in ("import_statement", "export_statement"):
                src = n.child_by_field_name("source")
            elif n.type == "call_expression" and text(n.child_by_field_name("function")) in ("require", "import"):
                args = n.child_by_field_name("arguments")
                src = args.named_children[0] if args is not None and args.named_children else None
            if src is not None and src.type == "string":
                found.append(text(src)[1:-1])
    return found

FUNCTIONS = {"function_definition", "function_declaration", "method_definition", "arrow_function",
             "function_expression", "method_declaration", "constructor_declaration"}
DECISIONS = {"if_statement", "elif_clause", "for_statement", "for_in_statement", "enhanced_for_statement",
             "for_range_loop", "while_statement", "do_statement", "case_clause", "switch_case", "case_statement",
             "catch_clause", "except_clause", "conditional_expression", "ternary_expression", "boolean_operator"}

def structure(path: str, source: bytes, long_lines: int = 60) -> dict:
    """complexity = count of branching nodes in the file (an approximation, not exact McCabe)."""
    result = {"complexity": 0, "long_functions": 0, "max_function_lines": 0}
    parser = parser_for(path)
    stack = [parser.parse(source).root_node] if parser else []
    while stack:
        n = stack.pop()
        stack.extend(n.children)
        op = n.child_by_field_name("operator") if n.type == "binary_expression" else None
        if n.is_named and (n.type in DECISIONS or (op is not None and op.type in ("&&", "||"))):
            result["complexity"] += 1
        if n.is_named and n.type in FUNCTIONS:
            length = n.end_point[0] - n.start_point[0] + 1
            result["max_function_lines"] = max(result["max_function_lines"], length)
            result["long_functions"] += length > long_lines
    return result
