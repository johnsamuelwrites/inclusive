#
# SPDX-FileCopyrightText: 2022 John Samuel <johnsamuelwrites@gmail.com>
#
# SPDX-License-Identifier: GPL-3.0-or-later
#

"""Read text and locate documentation in Python source."""

import ast
import io
import tokenize


def docstring_spans(source: str):
    """Yield character ranges of Python docstring literals in source order."""
    owners = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
    starts = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, owners) and ast.get_docstring(node, clean=False) is not None:
            value = node.body[0].value
            starts.add((value.lineno, value.col_offset))

    # A docstring can contain adjacent literals with comments between them.
    # AST columns count UTF-8 bytes, while token columns count characters.
    offsets = [0]
    for line in io.StringIO(source):
        offsets.append(offsets[-1] + len(line))
    in_docstring = False
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type == tokenize.NEWLINE or token.string == ";":
            in_docstring = False
        elif token.type == tokenize.STRING:
            line, column = token.start
            position = (line, len(token.line[:column].encode("utf-8")))
            if position in starts:
                in_docstring = True
            if in_docstring:
                literal = token.string.lstrip("rRuU")
                quotes = 3 if literal.startswith(('"""', "'''")) else 1
                end = offsets[line - 1] + column + len(token.string)
                yield end - len(literal) + quotes, end - quotes


def read_input_from_terminal():
    """
    Read input from the terminal.
    The user needs to enter CTRL+D to stop
    """
    text = None
    try:
        text = input()
    except EOFError:
        text = ""

    return text
