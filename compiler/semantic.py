"""
===========================================================================
PHASE 3: SEMANTIC ANALYSIS
===========================================================================

WHAT IT DOES:
  The Semantic Analyzer walks the AST (tree from the Parser) and checks
  that the program makes LOGICAL sense — things the grammar alone can't
  catch.

WHAT THE PARSER CAN'T CATCH:
  The parser ensures "int x = 10;" is syntactically valid.
  But it can't catch:
    - Using a variable 'y' that was never declared
    - Declaring 'int x' twice in the same scope
    - Assigning a float to a char (type mismatch)

KEY DATA STRUCTURE — SYMBOL TABLE:
  A Symbol Table records every declared variable and its attributes.
  
  Since variables can be declared inside blocks (if/while/for), we need
  SCOPED symbol tables. We implement this as a STACK of dictionaries:
  
    Scope Stack (top = innermost scope):
    ┌──────────────────────┐
    │ { "i": int }         │  ← for-loop scope
    ├──────────────────────┤
    │ { "result": int }    │  ← if-block scope
    ├──────────────────────┤
    │ { "x": int, "y": int }│ ← global scope
    └──────────────────────┘
  
  When looking up a variable, we search from TOP to BOTTOM.
  This means inner scopes can "shadow" outer scopes.
  When we exit a block ('}'), we POP the top scope — its variables are gone.
===========================================================================
"""

from parser import (
    Program, VarDeclaration, Assignment, IfStatement, WhileStatement,
    ForStatement, Block, BinaryOp, UnaryOp, Literal, Identifier
)


# ═══════════════════════════════════════════════════════════════════════
# SYMBOL TABLE
# ═══════════════════════════════════════════════════════════════════════

class SymbolTable:
    """
    A scoped symbol table implemented as a stack of dictionaries.
    
    Each dictionary maps: variable_name → { 'type': 'int'/'float'/'char' }
    
    Operations:
      enter_scope()       — push a new empty scope (entering a { block })
      exit_scope()        — pop the top scope (leaving a } block)
      declare(name, type) — add variable to CURRENT (top) scope
      lookup(name)        — search all scopes from top to bottom
    """

    def __init__(self):
        # Start with one global scope
        self.scopes = [{}]

    def enter_scope(self):
        """
        Push a new empty scope onto the stack.
        Called when entering a new block: { ... }
        """
        self.scopes.append({})

    def exit_scope(self):
        """
        Pop the top scope off the stack.
        Called when leaving a block: }
        All variables declared in that block are now inaccessible.
        """
        if len(self.scopes) > 1:
            return self.scopes.pop()
        return None

    def declare(self, name, var_type, line):
        """
        Declare a new variable in the CURRENT (innermost) scope.
        
        Error if the same name already exists in THIS scope (redeclaration).
        Note: It's OK if the name exists in an OUTER scope — that's shadowing.
        """
        current_scope = self.scopes[-1]
        if name in current_scope:
            raise Exception(
                f"Semantic Error, Line {line}: "
                f"Variable '{name}' is already declared in this scope"
            )
        current_scope[name] = {'type': var_type, 'line': line}

    def lookup(self, name, line):
        """
        Look up a variable by searching from innermost to outermost scope.
        
        This is how scoping works:
          - First check the current block's variables
          - Then the enclosing block
          - Then the global scope
        
        Error if not found anywhere → undeclared variable.
        """
        # Search from top of stack (innermost) to bottom (outermost)
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        
        raise Exception(
            f"Semantic Error, Line {line}: "
            f"Variable '{name}' is not declared"
        )

    def display(self):
        """Print all scopes for debugging."""
        print("  Symbol Table Scopes:")
        for i, scope in enumerate(self.scopes):
            level = "Global" if i == 0 else f"Level {i}"
            print(f"    [{level}] {scope}")


# ═══════════════════════════════════════════════════════════════════════
# SEMANTIC ANALYZER
# ═══════════════════════════════════════════════════════════════════════

class SemanticAnalyzer:
    """
    Walks the AST and performs semantic checks:
      1. Declaration checks: is the variable declared before use?
      2. Redeclaration checks: is a variable declared twice in same scope?
      3. Type checking: are operations type-compatible?
    
    Also builds and maintains the Symbol Table.
    """

    def __init__(self):
        self.symbol_table = SymbolTable()
        self.errors = []  # Collect all errors instead of stopping at first one

    def analyze(self, node):
        """
        Main entry point. Dispatch to the appropriate handler
        based on the AST node type.
        
        This is the VISITOR PATTERN: one method per node type.
        """
        if isinstance(node, Program):
            return self.analyze_program(node)
        elif isinstance(node, VarDeclaration):
            return self.analyze_var_declaration(node)
        elif isinstance(node, Assignment):
            return self.analyze_assignment(node)
        elif isinstance(node, IfStatement):
            return self.analyze_if(node)
        elif isinstance(node, WhileStatement):
            return self.analyze_while(node)
        elif isinstance(node, ForStatement):
            return self.analyze_for(node)
        elif isinstance(node, Block):
            return self.analyze_block(node)
        elif isinstance(node, BinaryOp):
            return self.analyze_binary_op(node)
        elif isinstance(node, UnaryOp):
            return self.analyze_unary_op(node)
        elif isinstance(node, Literal):
            return self.analyze_literal(node)
        elif isinstance(node, Identifier):
            return self.analyze_identifier(node)
        else:
            self.errors.append(f"Unknown AST node type: {type(node).__name__}")
            return None

    # ── Program ─────────────────────────────────────────────────────────

    def analyze_program(self, node):
        """Analyze every statement in the program."""
        for stmt in node.statements:
            self.analyze(stmt)

    # ── Variable Declaration ────────────────────────────────────────────

    def analyze_var_declaration(self, node):
        """
        int x = 10;
        
        Steps:
          1. Add 'x' with type 'int' to the symbol table.
             → Error if 'x' already exists in this scope.
          2. If there's an initializer (= 10), analyze the expression
             and check type compatibility.
        """
        try:
            self.symbol_table.declare(node.name, node.var_type, node.line)
        except Exception as e:
            self.errors.append(str(e))

        if node.value is not None:
            value_type = self.analyze(node.value)
            # Type compatibility check
            if value_type is not None:
                self._check_type_compat(node.var_type, value_type, node.line, node.name)

    # ── Assignment ──────────────────────────────────────────────────────

    def analyze_assignment(self, node):
        """
        x = 5 + 3;
        
        Steps:
          1. Look up 'x' in the symbol table.
             → Error if 'x' was never declared.
          2. Analyze the right-hand side expression.
          3. Check that the RHS type is compatible with x's declared type.
        """
        var_info = None
        try:
            var_info = self.symbol_table.lookup(node.name, node.line)
        except Exception as e:
            self.errors.append(str(e))

        value_type = self.analyze(node.value)

        if var_info and value_type:
            self._check_type_compat(var_info['type'], value_type, node.line, node.name)

    # ── If Statement ────────────────────────────────────────────────────

    def analyze_if(self, node):
        """
        Analyze condition, then if-body and else-body.
        Each body gets its own scope.
        """
        self.analyze(node.condition)
        self.analyze(node.if_body)
        if node.else_body:
            self.analyze(node.else_body)

    # ── While Statement ─────────────────────────────────────────────────

    def analyze_while(self, node):
        """Analyze condition and body."""
        self.analyze(node.condition)
        self.analyze(node.body)

    # ── For Statement ───────────────────────────────────────────────────

    def analyze_for(self, node):
        """
        The for loop: for (init; condition; update) { body }
        We enter a scope for the entire for construct so that
        the init variable is visible in condition, update, and body.
        """
        self.symbol_table.enter_scope()
        self.analyze(node.init)
        self.analyze(node.condition)
        self.analyze(node.update)
        self.analyze(node.body)
        self.symbol_table.exit_scope()

    # ── Block ───────────────────────────────────────────────────────────

    def analyze_block(self, node):
        """
        Enter a new scope for the block, analyze all statements,
        then exit the scope.
        """
        self.symbol_table.enter_scope()
        for stmt in node.statements:
            self.analyze(stmt)
        self.symbol_table.exit_scope()

    # ── Binary Operation ────────────────────────────────────────────────

    def analyze_binary_op(self, node):
        """
        Analyze both sides and determine the result type.
        
        Type rules:
          - int OP int     → int
          - float OP float → float
          - int OP float   → float (promotion)
          - Comparison ops → int (0 or 1, used as boolean)
        """
        left_type = self.analyze(node.left)
        right_type = self.analyze(node.right)

        if left_type is None or right_type is None:
            return None

        # Comparison and logical operators always produce int (0 or 1)
        if node.op in ('<', '>', '<=', '>=', '==', '!=', '&&', '||'):
            return 'int'

        # Arithmetic: promote to float if either operand is float
        if left_type == 'float' or right_type == 'float':
            return 'float'

        return left_type  # both are int → int

    # ── Unary Operation ─────────────────────────────────────────────────

    def analyze_unary_op(self, node):
        """Analyze the operand and return its type."""
        operand_type = self.analyze(node.operand)
        if node.op == '!':
            return 'int'  # logical NOT produces int
        return operand_type  # unary minus preserves type

    # ── Literal ─────────────────────────────────────────────────────────

    def analyze_literal(self, node):
        """Return the type of the literal value."""
        return node.lit_type  # 'int', 'float', or 'char'

    # ── Identifier ──────────────────────────────────────────────────────

    def analyze_identifier(self, node):
        """
        Look up the variable in the symbol table and return its type.
        Error if it's not declared.
        """
        try:
            info = self.symbol_table.lookup(node.name, node.line)
            return info['type']
        except Exception as e:
            self.errors.append(str(e))
            return None

    # ── Type Compatibility Check ────────────────────────────────────────

    def _check_type_compat(self, declared_type, value_type, line, name):
        """
        Check if assigning value_type to a variable of declared_type is OK.
        
        Rules (simplified):
          - Same type → always OK
          - int ↔ float → OK (implicit promotion/truncation, we warn)
          - char ↔ int → OK (ASCII value)
          - char ↔ float → warning
        """
        if declared_type == value_type:
            return  # Perfect match
        
        # Allow int-float mixing with a note
        compatible_pairs = [
            ('int', 'float'), ('float', 'int'),
            ('int', 'char'), ('char', 'int'),
        ]
        if (declared_type, value_type) not in compatible_pairs:
            self.errors.append(
                f"Semantic Warning, Line {line}: "
                f"Assigning {value_type} to '{name}' (declared as {declared_type})"
            )


# ─── Quick Test ─────────────────────────────────────────────────────────

if __name__ == '__main__':
    from lexer import Lexer
    from parser import Parser, print_ast

    sample = """
    int x = 10;
    float y = 3.14;
    int z = x + y;
    if (x > 5) {
        int a = 1;
        z = a + x;
    }
    while (z > 0) {
        z = z - 1;
    }
    """

    print("=" * 50)
    print("SEMANTIC ANALYSIS OUTPUT")
    print("=" * 50)

    lexer = Lexer(sample)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    ast = parser.parse_program()

    analyzer = SemanticAnalyzer()
    analyzer.analyze(ast)

    # Show symbol table state
    print("\n  Final Symbol Table:")
    analyzer.symbol_table.display()

    # Show errors
    if analyzer.errors:
        print("\n  Errors/Warnings:")
        for err in analyzer.errors:
            print(f"    ⚠ {err}")
    else:
        print("\n  ✓ No semantic errors found!")
