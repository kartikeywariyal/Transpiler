"""
===========================================================================
PHASE 2: SYNTAX ANALYSIS (PARSER)
===========================================================================

WHAT IT DOES:
  The Parser takes the flat list of tokens from the Lexer and checks if
  they follow valid grammar rules. If they do, it builds an Abstract
  Syntax Tree (AST) — a tree structure that represents the program's logic.

WHY A TREE?
  Flat tokens:  [int, x, =, 5, +, 3, ;]
  
  But "5 + 3" is a SUB-EXPRESSION inside the assignment. A tree captures
  this nesting naturally:
  
       Assignment
       /        \\
    Ident(x)   BinaryOp(+)
               /          \\
          Literal(5)   Literal(3)

HOW — RECURSIVE DESCENT PARSING:
  We write ONE function per grammar rule. Each function:
    1. Looks at the current token (peek)
    2. Decides which sub-rule to apply
    3. Calls other rule functions recursively
    4. Returns an AST node
    
  "Recursive" because rules call each other.
  "Descent" because we descend from the top rule (program) down to atoms.

OPERATOR PRECEDENCE (lowest to highest):
  ||  →  &&  →  ==, !=  →  <, >, <=, >=  →  +, -  →  *, /, %  →  !, - (unary)
  
  Each level is a separate function, and they call the NEXT HIGHER level.
  This naturally enforces that * binds tighter than +.
===========================================================================
"""

from lexer import Token, KEYWORD, IDENTIFIER, INTEGER, FLOAT_LIT, CHAR_LIT, OPERATOR, PUNCTUATION, EOF


# ═══════════════════════════════════════════════════════════════════════
# AST NODE CLASSES
# ═══════════════════════════════════════════════════════════════════════
# Each node represents one construct in the program.
# The tree is built by composing these nodes together.

class Program:
    """Root node. Contains a list of all top-level statements."""
    def __init__(self, statements):
        self.statements = statements

    def __repr__(self):
        return f"Program({self.statements})"


class VarDeclaration:
    """
    A variable declaration, optionally with initialization.
    Example: int x = 10;  →  VarDeclaration('int', 'x', Literal(10))
    Example: int x;       →  VarDeclaration('int', 'x', None)
    """
    def __init__(self, var_type, name, value, line):
        self.var_type = var_type   # 'int', 'float', or 'char'
        self.name = name           # variable name
        self.value = value         # expression node or None
        self.line = line

    def __repr__(self):
        return f"VarDecl({self.var_type} {self.name} = {self.value})"


class Assignment:
    """
    An assignment statement.
    Example: x = 5 + 3;  →  Assignment('x', BinaryOp(+, 5, 3))
    """
    def __init__(self, name, value, line):
        self.name = name
        self.value = value
        self.line = line

    def __repr__(self):
        return f"Assign({self.name} = {self.value})"


class IfStatement:
    """
    An if/else construct.
    Example: if (x > 0) { ... } else { ... }
    """
    def __init__(self, condition, if_body, else_body, line):
        self.condition = condition   # expression node
        self.if_body = if_body       # Block node
        self.else_body = else_body   # Block node or None
        self.line = line

    def __repr__(self):
        return f"If({self.condition}, then={self.if_body}, else={self.else_body})"


class WhileStatement:
    """
    A while loop.
    Example: while (x < 10) { ... }
    """
    def __init__(self, condition, body, line):
        self.condition = condition
        self.body = body
        self.line = line

    def __repr__(self):
        return f"While({self.condition}, {self.body})"


class ForStatement:
    """
    A for loop.
    Example: for (i = 0; i < 10; i = i + 1) { ... }
    
    We parse it as: for ( init ; condition ; update ) block
    - init: an assignment statement (without the semicolon consumed separately)
    - condition: an expression
    - update: an assignment (without semicolon)
    """
    def __init__(self, init, condition, update, body, line):
        self.init = init           # Assignment node
        self.condition = condition # expression node
        self.update = update       # Assignment node
        self.body = body           # Block node
        self.line = line

    def __repr__(self):
        return f"For(init={self.init}, cond={self.condition}, upd={self.update}, {self.body})"


class Block:
    """
    A block of statements enclosed in { ... }.
    """
    def __init__(self, statements):
        self.statements = statements

    def __repr__(self):
        return f"Block({self.statements})"


class BinaryOp:
    """
    A binary operation: left OPERATOR right
    Example: 5 + 3 → BinaryOp('+', Literal(5), Literal(3))
    """
    def __init__(self, op, left, right, line):
        self.op = op
        self.left = left
        self.right = right
        self.line = line

    def __repr__(self):
        return f"({self.left} {self.op} {self.right})"


class UnaryOp:
    """
    A unary operation: OPERATOR operand
    Example: !flag → UnaryOp('!', Identifier('flag'))
    Example: -x   → UnaryOp('-', Identifier('x'))
    """
    def __init__(self, op, operand, line):
        self.op = op
        self.operand = operand
        self.line = line

    def __repr__(self):
        return f"({self.op}{self.operand})"


class Literal:
    """
    A constant value: number or character.
    Example: 42     → Literal(42, 'int')
             3.14   → Literal(3.14, 'float')
             'a'    → Literal('a', 'char')
    """
    def __init__(self, value, lit_type, line):
        self.value = value
        self.lit_type = lit_type   # 'int', 'float', or 'char'
        self.line = line

    def __repr__(self):
        return f"{self.value}"


class Identifier:
    """
    A variable reference.
    Example: x → Identifier('x')
    """
    def __init__(self, name, line):
        self.name = name
        self.line = line

    def __repr__(self):
        return f"{self.name}"


# ═══════════════════════════════════════════════════════════════════════
# PARSER CLASS
# ═══════════════════════════════════════════════════════════════════════

class Parser:
    """
    Recursive Descent Parser.
    
    Takes a list of tokens and produces an AST (tree of nodes above).
    
    KEY METHODS:
      peek()    — Look at current token without consuming it.
      consume() — Check current token matches expected, then advance.
      
    One method per grammar rule:
      parse_program(), parse_statement(), parse_declaration(),
      parse_assignment(), parse_if(), parse_while(), parse_for(),
      parse_block(), parse_expression(), etc.
    """

    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0  # current position in token list

    # ── Navigation Helpers ──────────────────────────────────────────────

    def peek(self):
        """Return the current token without advancing."""
        return self.tokens[self.pos]

    def peek_next(self):
        """Return the token AFTER the current one (lookahead by 2)."""
        if self.pos + 1 < len(self.tokens):
            return self.tokens[self.pos + 1]
        return self.tokens[-1]  # EOF

    def consume(self, expected_type, expected_value=None):
        """
        Check that the current token matches what we expect, then advance.
        
        If it doesn't match, raise a SyntaxError with a helpful message.
        
        Example: consume(PUNCTUATION, ';')  — expects a semicolon
                 consume(IDENTIFIER)        — expects any identifier
        """
        token = self.peek()
        if token.type != expected_type:
            raise SyntaxError(
                f"Line {token.line}: Expected {expected_type} "
                f"but got {token.type} ('{token.value}')"
            )
        if expected_value is not None and token.value != expected_value:
            raise SyntaxError(
                f"Line {token.line}: Expected '{expected_value}' "
                f"but got '{token.value}'"
            )
        self.pos += 1
        return token

    # ── Top-Level Rule: Program ─────────────────────────────────────────
    # program → statement*

    def parse_program(self):
        """Parse the entire program as a sequence of statements."""
        statements = []
        while self.peek().type != EOF:
            statements.append(self.parse_statement())
        return Program(statements)

    # ── Statement ───────────────────────────────────────────────────────
    # statement → declaration | if_stmt | while_stmt | for_stmt | assignment | block

    def parse_statement(self):
        """
        Decide which kind of statement this is by looking at the current token.
        
        LOGIC:
          - Starts with 'int', 'float', 'char'? → it's a declaration
          - Starts with 'if'?                    → it's an if statement
          - Starts with 'while'?                 → it's a while loop
          - Starts with 'for'?                   → it's a for loop
          - Starts with '{'?                     → it's a block
          - Starts with an identifier?           → it's an assignment
        """
        token = self.peek()

        if token.type == KEYWORD and token.value in ('int', 'float', 'char'):
            return self.parse_declaration()
        elif token.type == KEYWORD and token.value == 'if':
            return self.parse_if()
        elif token.type == KEYWORD and token.value == 'while':
            return self.parse_while()
        elif token.type == KEYWORD and token.value == 'for':
            return self.parse_for()
        elif token.type == PUNCTUATION and token.value == '{':
            return self.parse_block()
        elif token.type == IDENTIFIER:
            return self.parse_assignment()
        else:
            raise SyntaxError(
                f"Line {token.line}: Unexpected token '{token.value}'"
            )

    # ── Declaration ─────────────────────────────────────────────────────
    # declaration → type IDENTIFIER ('=' expression)? ';'

    def parse_declaration(self):
        """
        Parse: int x;  OR  int x = 10;
        
        Steps:
          1. Consume the type keyword (int/float/char)
          2. Consume the identifier (variable name)
          3. Optionally: if next is '=', consume it + parse expression
          4. Consume the semicolon
        """
        type_token = self.consume(KEYWORD)  # e.g., 'int'
        name_token = self.consume(IDENTIFIER)

        value = None
        if self.peek().type == OPERATOR and self.peek().value == '=':
            self.consume(OPERATOR, '=')
            value = self.parse_expression()

        self.consume(PUNCTUATION, ';')
        return VarDeclaration(type_token.value, name_token.value, value, type_token.line)

    # ── Assignment ──────────────────────────────────────────────────────
    # assignment → IDENTIFIER '=' expression ';'

    def parse_assignment(self):
        """
        Parse: x = 5 + 3;
        
        Steps:
          1. Consume the identifier
          2. Consume '='
          3. Parse the right-hand side expression
          4. Consume ';'
        """
        name_token = self.consume(IDENTIFIER)
        self.consume(OPERATOR, '=')
        value = self.parse_expression()
        self.consume(PUNCTUATION, ';')
        return Assignment(name_token.value, value, name_token.line)

    # ── Assignment without semicolon (for 'for' loop update) ────────────

    def parse_assignment_no_semi(self):
        """Same as assignment but without consuming the trailing ';'.
        Used inside for-loop: for(init; cond; UPDATE)"""
        name_token = self.consume(IDENTIFIER)
        self.consume(OPERATOR, '=')
        value = self.parse_expression()
        return Assignment(name_token.value, value, name_token.line)

    # ── If Statement ────────────────────────────────────────────────────
    # if_stmt → 'if' '(' expression ')' block ('else' block)?

    def parse_if(self):
        """
        Parse: if (condition) { ... } else { ... }
        
        Steps:
          1. Consume 'if'
          2. Consume '('
          3. Parse the condition expression
          4. Consume ')'
          5. Parse the if-body block
          6. Optionally: if next is 'else', consume it + parse else-body block
        """
        token = self.consume(KEYWORD, 'if')
        self.consume(PUNCTUATION, '(')
        condition = self.parse_expression()
        self.consume(PUNCTUATION, ')')
        if_body = self.parse_block()

        else_body = None
        if self.peek().type == KEYWORD and self.peek().value == 'else':
            self.consume(KEYWORD, 'else')
            else_body = self.parse_block()

        return IfStatement(condition, if_body, else_body, token.line)

    # ── While Statement ─────────────────────────────────────────────────
    # while_stmt → 'while' '(' expression ')' block

    def parse_while(self):
        """
        Parse: while (condition) { ... }
        """
        token = self.consume(KEYWORD, 'while')
        self.consume(PUNCTUATION, '(')
        condition = self.parse_expression()
        self.consume(PUNCTUATION, ')')
        body = self.parse_block()
        return WhileStatement(condition, body, token.line)

    # ── For Statement ───────────────────────────────────────────────────
    # for_stmt → 'for' '(' assignment expression ';' assignment_no_semi ')' block

    def parse_for(self):
        """
        Parse: for (i = 0; i < 10; i = i + 1) { ... }
        
        Structure inside the parentheses:
          init:      i = 0;        (assignment WITH semicolon)
          condition: i < 10        (expression)
          ;                        (semicolon separator)
          update:    i = i + 1     (assignment WITHOUT semicolon)
        """
        token = self.consume(KEYWORD, 'for')
        self.consume(PUNCTUATION, '(')

        # Init part: an assignment ending with ';'
        init = self.parse_assignment()

        # Condition part: an expression, followed by ';'
        condition = self.parse_expression()
        self.consume(PUNCTUATION, ';')

        # Update part: an assignment WITHOUT ';'
        update = self.parse_assignment_no_semi()

        self.consume(PUNCTUATION, ')')
        body = self.parse_block()
        return ForStatement(init, condition, update, body, token.line)

    # ── Block ───────────────────────────────────────────────────────────
    # block → '{' statement* '}'

    def parse_block(self):
        """Parse a { ... } block containing zero or more statements."""
        self.consume(PUNCTUATION, '{')
        statements = []
        while not (self.peek().type == PUNCTUATION and self.peek().value == '}'):
            statements.append(self.parse_statement())
        self.consume(PUNCTUATION, '}')
        return Block(statements)

    # ══════════════════════════════════════════════════════════════════════
    # EXPRESSION PARSING — Operator Precedence via Recursive Descent
    # ══════════════════════════════════════════════════════════════════════
    #
    # To handle operator precedence correctly, we use a chain of functions.
    # Each function handles ONE level of precedence and calls the next
    # higher-precedence function.
    #
    # Lower precedence = called FIRST (further from the leaves of the tree)
    #
    # Chain (lowest → highest precedence):
    #   expression → logic_or → logic_and → equality → comparison
    #   → addition → multiplication → unary → primary
    #
    # WHY THIS WORKS:
    #   Consider: 2 + 3 * 4
    #   parse_addition() first reads "2", then sees "+", calls parse_multiplication()
    #   parse_multiplication() reads "3", sees "*", reads "4", returns BinaryOp(*, 3, 4)
    #   parse_addition() gets back BinaryOp(*, 3, 4) as the right side
    #   Result: BinaryOp(+, 2, BinaryOp(*, 3, 4))  →  2 + (3 * 4)  ✓

    def parse_expression(self):
        """Entry point for expression parsing. Starts at lowest precedence."""
        return self.parse_logic_or()

    def parse_logic_or(self):
        """Handle: expr || expr"""
        left = self.parse_logic_and()
        while self.peek().type == OPERATOR and self.peek().value == '||':
            op = self.consume(OPERATOR).value
            right = self.parse_logic_and()
            left = BinaryOp(op, left, right, self.peek().line)
        return left

    def parse_logic_and(self):
        """Handle: expr && expr"""
        left = self.parse_equality()
        while self.peek().type == OPERATOR and self.peek().value == '&&':
            op = self.consume(OPERATOR).value
            right = self.parse_equality()
            left = BinaryOp(op, left, right, self.peek().line)
        return left

    def parse_equality(self):
        """Handle: expr == expr  |  expr != expr"""
        left = self.parse_comparison()
        while self.peek().type == OPERATOR and self.peek().value in ('==', '!='):
            op = self.consume(OPERATOR).value
            right = self.parse_comparison()
            left = BinaryOp(op, left, right, self.peek().line)
        return left

    def parse_comparison(self):
        """Handle: expr < expr  |  expr > expr  |  expr <= expr  |  expr >= expr"""
        left = self.parse_addition()
        while self.peek().type == OPERATOR and self.peek().value in ('<', '>', '<=', '>='):
            op = self.consume(OPERATOR).value
            right = self.parse_addition()
            left = BinaryOp(op, left, right, self.peek().line)
        return left

    def parse_addition(self):
        """Handle: expr + expr  |  expr - expr"""
        left = self.parse_multiplication()
        while self.peek().type == OPERATOR and self.peek().value in ('+', '-'):
            op = self.consume(OPERATOR).value
            right = self.parse_multiplication()
            left = BinaryOp(op, left, right, self.peek().line)
        return left

    def parse_multiplication(self):
        """Handle: expr * expr  |  expr / expr  |  expr % expr"""
        left = self.parse_unary()
        while self.peek().type == OPERATOR and self.peek().value in ('*', '/', '%'):
            op = self.consume(OPERATOR).value
            right = self.parse_unary()
            left = BinaryOp(op, left, right, self.peek().line)
        return left

    def parse_unary(self):
        """
        Handle unary operators: !expr  |  -expr
        These have the highest precedence (aside from atoms).
        
        If current token is '!' or '-', consume it and recursively parse.
        Otherwise, fall through to parse_primary().
        """
        if self.peek().type == OPERATOR and self.peek().value in ('!', '-'):
            op_token = self.consume(OPERATOR)
            operand = self.parse_unary()  # recursive: handles !!x, --x
            return UnaryOp(op_token.value, operand, op_token.line)
        return self.parse_primary()

    def parse_primary(self):
        """
        Parse the most basic, atomic expressions:
          - Integer literal:  42
          - Float literal:    3.14
          - Char literal:     'a'
          - Identifier:       x
          - Parenthesized:    (expr)
        """
        token = self.peek()

        if token.type == INTEGER:
            self.pos += 1
            return Literal(token.value, 'int', token.line)

        elif token.type == FLOAT_LIT:
            self.pos += 1
            return Literal(token.value, 'float', token.line)

        elif token.type == CHAR_LIT:
            self.pos += 1
            return Literal(token.value, 'char', token.line)

        elif token.type == IDENTIFIER:
            self.pos += 1
            return Identifier(token.name if hasattr(token, 'name') else token.value, token.line)

        elif token.type == PUNCTUATION and token.value == '(':
            self.consume(PUNCTUATION, '(')
            expr = self.parse_expression()
            self.consume(PUNCTUATION, ')')
            return expr

        else:
            raise SyntaxError(
                f"Line {token.line}: Unexpected token '{token.value}' in expression"
            )


# ═══════════════════════════════════════════════════════════════════════
# PRETTY PRINTER — Visualize the AST as an indented tree
# ═══════════════════════════════════════════════════════════════════════

def print_ast(node, indent=0):
    """Recursively print the AST in a human-readable indented format."""
    prefix = "  " * indent

    if isinstance(node, Program):
        print(f"{prefix}Program")
        for stmt in node.statements:
            print_ast(stmt, indent + 1)

    elif isinstance(node, VarDeclaration):
        print(f"{prefix}VarDecl: {node.var_type} {node.name}", end="")
        if node.value:
            print(f" =")
            print_ast(node.value, indent + 2)
        else:
            print()

    elif isinstance(node, Assignment):
        print(f"{prefix}Assign: {node.name} =")
        print_ast(node.value, indent + 2)

    elif isinstance(node, IfStatement):
        print(f"{prefix}If:")
        print(f"{prefix}  Condition:")
        print_ast(node.condition, indent + 3)
        print(f"{prefix}  Then:")
        print_ast(node.if_body, indent + 3)
        if node.else_body:
            print(f"{prefix}  Else:")
            print_ast(node.else_body, indent + 3)

    elif isinstance(node, WhileStatement):
        print(f"{prefix}While:")
        print(f"{prefix}  Condition:")
        print_ast(node.condition, indent + 3)
        print(f"{prefix}  Body:")
        print_ast(node.body, indent + 3)

    elif isinstance(node, ForStatement):
        print(f"{prefix}For:")
        print(f"{prefix}  Init:")
        print_ast(node.init, indent + 3)
        print(f"{prefix}  Condition:")
        print_ast(node.condition, indent + 3)
        print(f"{prefix}  Update:")
        print_ast(node.update, indent + 3)
        print(f"{prefix}  Body:")
        print_ast(node.body, indent + 3)

    elif isinstance(node, Block):
        print(f"{prefix}Block")
        for stmt in node.statements:
            print_ast(stmt, indent + 1)

    elif isinstance(node, BinaryOp):
        print(f"{prefix}BinaryOp: {node.op}")
        print_ast(node.left, indent + 1)
        print_ast(node.right, indent + 1)

    elif isinstance(node, UnaryOp):
        print(f"{prefix}UnaryOp: {node.op}")
        print_ast(node.operand, indent + 1)

    elif isinstance(node, Literal):
        print(f"{prefix}Literal: {node.value} ({node.lit_type})")

    elif isinstance(node, Identifier):
        print(f"{prefix}Ident: {node.name}")

    else:
        print(f"{prefix}Unknown node: {node}")


# ─── Quick Test ─────────────────────────────────────────────────────────

if __name__ == '__main__':
    from lexer import Lexer

    sample = """
    int x = 10;
    int y = 20;
    int result = 0;
    if (x > y) {
        result = x - y;
    } else {
        result = y - x;
    }
    while (result > 0) {
        result = result - 1;
    }
    """

    print("=" * 50)
    print("PARSER OUTPUT — Abstract Syntax Tree")
    print("=" * 50)

    lexer = Lexer(sample)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    ast = parser.parse_program()
    print_ast(ast)
