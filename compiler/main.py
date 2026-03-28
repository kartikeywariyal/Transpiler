"""
===========================================================================
MAIN DRIVER — TIES ALL 4 PHASES TOGETHER
===========================================================================

Usage:
    python3 main.py test_input.c

Pipeline:
    Source Code → Lexer → Parser → Semantic Analyzer → TAC Generator
                 (tokens)  (AST)    (validated AST)     (TAC output)

Each phase's output is printed so you can see the transformation at every step.
===========================================================================
"""

import sys
from lexer import Lexer
from parser import Parser, print_ast
from semantic import SemanticAnalyzer
from tac_generator import TACGenerator


def main():
    # ── Step 0: Read the source file ────────────────────────────────────
    if len(sys.argv) < 2:
        print("Usage: python3 main.py <source_file.c>")
        sys.exit(1)

    filename = sys.argv[1]
    try:
        with open(filename, 'r') as f:
            source_code = f.read()
    except FileNotFoundError:
        print(f"Error: File '{filename}' not found.")
        sys.exit(1)

    print(f"\n{'='*60}")
    print(f"  TRANSPILER/COMPILER — Processing: {filename}")
    print(f"{'='*60}")

    # ════════════════════════════════════════════════════════════════════
    # PHASE 1: LEXICAL ANALYSIS
    # ════════════════════════════════════════════════════════════════════
    print(f"\n{'─'*60}")
    print("  PHASE 1: LEXICAL ANALYSIS (Tokenization)")
    print(f"{'─'*60}")

    lexer = Lexer(source_code)
    try:
        tokens = lexer.tokenize()
    except SyntaxError as e:
        print(f"\n  ✗ Lexer Error: {e}")
        sys.exit(1)

    for tok in tokens:
        print(f"  {tok}")
    print(f"\n  ✓ Lexer produced {len(tokens)} tokens (including EOF)")

    # ════════════════════════════════════════════════════════════════════
    # PHASE 2: SYNTAX ANALYSIS (Parsing → AST)
    # ════════════════════════════════════════════════════════════════════
    print(f"\n{'─'*60}")
    print("  PHASE 2: SYNTAX ANALYSIS (Parsing → AST)")
    print(f"{'─'*60}")

    parser = Parser(tokens)
    try:
        ast = parser.parse_program()
    except SyntaxError as e:
        print(f"\n  ✗ Parser Error: {e}")
        sys.exit(1)

    print_ast(ast)
    print(f"\n  ✓ AST constructed successfully")

    # ════════════════════════════════════════════════════════════════════
    # PHASE 3: SEMANTIC ANALYSIS (Symbol Table + Type Checking)
    # ════════════════════════════════════════════════════════════════════
    print(f"\n{'─'*60}")
    print("  PHASE 3: SEMANTIC ANALYSIS (Symbol Table + Checks)")
    print(f"{'─'*60}")

    analyzer = SemanticAnalyzer()
    analyzer.analyze(ast)

    analyzer.symbol_table.display()

    if analyzer.errors:
        print(f"\n  Errors/Warnings ({len(analyzer.errors)}):")
        for err in analyzer.errors:
            print(f"    ⚠ {err}")
    else:
        print(f"\n  ✓ No semantic errors found!")

    # ════════════════════════════════════════════════════════════════════
    # PHASE 4: INTERMEDIATE CODE GENERATION (TAC)
    # ════════════════════════════════════════════════════════════════════
    print(f"\n{'─'*60}")
    print("  PHASE 4: THREE-ADDRESS CODE (TAC) Generation")
    print(f"{'─'*60}")

    tac_gen = TACGenerator()
    tac_gen.generate(ast)
    tac_output = tac_gen.get_tac()

    print(tac_output)
    print(f"\n  ✓ Generated {len(tac_gen.instructions)} TAC instructions")

    # ════════════════════════════════════════════════════════════════════
    # DONE
    # ════════════════════════════════════════════════════════════════════
    print(f"\n{'='*60}")
    print("  ✓ ALL PHASES COMPLETED SUCCESSFULLY")
    print(f"{'='*60}\n")


if __name__ == '__main__':
    main()
