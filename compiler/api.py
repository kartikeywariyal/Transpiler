"""
===========================================================================
API WRAPPER — JSON Output for Web Interface
===========================================================================

Reads C source code from stdin, runs compiler phases, and outputs
structured JSON to stdout. Called by the Express.js backend.

Usage:
    echo "int x = 10;" | python3 api.py --phase all
    echo "int x = 10;" | python3 api.py --phase lexer
    echo "int x = 10;" | python3 api.py --phase parser
    echo "int x = 10;" | python3 api.py --phase semantic
    echo "int x = 10;" | python3 api.py --phase tac

Output: JSON object with results from each requested phase.
===========================================================================
"""

import sys
import json
import argparse
import io

from lexer import Lexer, Token
from parser import Parser, print_ast, Program, VarDeclaration, Assignment, IfStatement, WhileStatement, ForStatement, Block, BinaryOp, UnaryOp, Literal, Identifier
from semantic import SemanticAnalyzer
from tac_generator import TACGenerator


def tokens_to_json(tokens):
    """Convert token list to JSON-serializable list."""
    return [
        {
            'type': tok.type,
            'value': repr(tok.value) if isinstance(tok.value, str) and tok.type == 'CHAR_LIT' else tok.value,
            'line': tok.line
        }
        for tok in tokens
    ]


def ast_to_json(node):
    """Convert AST node to JSON-serializable dict."""
    if isinstance(node, Program):
        return {
            'type': 'Program',
            'statements': [ast_to_json(s) for s in node.statements]
        }
    elif isinstance(node, VarDeclaration):
        result = {
            'type': 'VarDeclaration',
            'varType': node.var_type,
            'name': node.name,
            'line': node.line
        }
        if node.value:
            result['value'] = ast_to_json(node.value)
        return result
    elif isinstance(node, Assignment):
        return {
            'type': 'Assignment',
            'name': node.name,
            'value': ast_to_json(node.value),
            'line': node.line
        }
    elif isinstance(node, IfStatement):
        result = {
            'type': 'IfStatement',
            'condition': ast_to_json(node.condition),
            'ifBody': ast_to_json(node.if_body),
            'line': node.line
        }
        if node.else_body:
            result['elseBody'] = ast_to_json(node.else_body)
        return result
    elif isinstance(node, WhileStatement):
        return {
            'type': 'WhileStatement',
            'condition': ast_to_json(node.condition),
            'body': ast_to_json(node.body),
            'line': node.line
        }
    elif isinstance(node, ForStatement):
        return {
            'type': 'ForStatement',
            'init': ast_to_json(node.init),
            'condition': ast_to_json(node.condition),
            'update': ast_to_json(node.update),
            'body': ast_to_json(node.body),
            'line': node.line
        }
    elif isinstance(node, Block):
        return {
            'type': 'Block',
            'statements': [ast_to_json(s) for s in node.statements]
        }
    elif isinstance(node, BinaryOp):
        return {
            'type': 'BinaryOp',
            'op': node.op,
            'left': ast_to_json(node.left),
            'right': ast_to_json(node.right),
            'line': node.line
        }
    elif isinstance(node, UnaryOp):
        return {
            'type': 'UnaryOp',
            'op': node.op,
            'operand': ast_to_json(node.operand),
            'line': node.line
        }
    elif isinstance(node, Literal):
        return {
            'type': 'Literal',
            'value': node.value,
            'litType': node.lit_type,
            'line': node.line
        }
    elif isinstance(node, Identifier):
        return {
            'type': 'Identifier',
            'name': node.name,
            'line': node.line
        }
    else:
        return {'type': 'Unknown', 'repr': str(node)}


def ast_to_text(node):
    """Capture the print_ast output as a string."""
    old_stdout = sys.stdout
    sys.stdout = buffer = io.StringIO()
    print_ast(node)
    sys.stdout = old_stdout
    return buffer.getvalue()


def symbol_table_to_json(symbol_table):
    """Convert symbol table scopes to JSON."""
    scopes = []
    for i, scope in enumerate(symbol_table.scopes):
        level = "Global" if i == 0 else f"Level {i}"
        entries = []
        for name, info in scope.items():
            entries.append({
                'name': name,
                'type': info['type'],
                'line': info['line']
            })
        scopes.append({'level': level, 'entries': entries})
    return scopes


def run_pipeline(source_code, phase='all'):
    """
    Run the compiler pipeline up to the specified phase.
    Returns a result dictionary.
    """
    result = {
        'success': True,
        'phase': phase,
        'errors': []
    }

    # ── Phase 1: Lexical Analysis ──
    try:
        lexer = Lexer(source_code)
        tokens = lexer.tokenize()
        result['tokens'] = tokens_to_json(tokens)
        result['tokenCount'] = len(tokens)
    except SyntaxError as e:
        result['success'] = False
        result['errors'].append({'phase': 'lexer', 'message': str(e)})
        return result

    if phase == 'lexer':
        return result

    # ── Phase 2: Syntax Analysis ──
    try:
        parser = Parser(tokens)
        ast = parser.parse_program()
        result['ast'] = ast_to_json(ast)
        result['astText'] = ast_to_text(ast)
    except SyntaxError as e:
        result['success'] = False
        result['errors'].append({'phase': 'parser', 'message': str(e)})
        return result

    if phase == 'parser':
        return result

    # ── Phase 3: Semantic Analysis ──
    try:
        analyzer = SemanticAnalyzer()
        analyzer.analyze(ast)
        result['semantic'] = {
            'symbolTable': symbol_table_to_json(analyzer.symbol_table),
            'errors': analyzer.errors
        }
        if analyzer.errors:
            result['semantic']['hasWarnings'] = True
    except Exception as e:
        result['success'] = False
        result['errors'].append({'phase': 'semantic', 'message': str(e)})
        return result

    if phase == 'semantic':
        return result

    # ── Phase 4: TAC Generation ──
    try:
        tac_gen = TACGenerator()
        tac_gen.generate(ast)
        result['tac'] = {
            'code': tac_gen.get_tac(),
            'instructions': tac_gen.instructions,
            'instructionCount': len(tac_gen.instructions)
        }
    except Exception as e:
        result['success'] = False
        result['errors'].append({'phase': 'tac', 'message': str(e)})
        return result

    return result


def main():
    arg_parser = argparse.ArgumentParser(description='Compiler API — JSON output')
    arg_parser.add_argument(
        '--phase',
        choices=['lexer', 'parser', 'semantic', 'tac', 'all'],
        default='all',
        help='Run up to this phase (default: all)'
    )
    args = arg_parser.parse_args()

    # Read source code from stdin
    source_code = sys.stdin.read()

    if not source_code.strip():
        print(json.dumps({
            'success': False,
            'errors': [{'phase': 'input', 'message': 'No source code provided'}]
        }))
        sys.exit(1)

    result = run_pipeline(source_code, args.phase)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
