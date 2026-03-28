"""
===========================================================================
PHASE 4: INTERMEDIATE CODE GENERATION — THREE-ADDRESS CODE (TAC)
===========================================================================

WHAT IT DOES:
  Converts the AST into a LINEAR sequence of simple instructions.
  Each instruction has AT MOST three operands (hence "three-address").

WHY TAC?
  - The AST is a tree — great for analysis, but CPUs execute linearly.
  - TAC is a "flat", low-level representation close to assembly.
  - Each complex expression gets broken into simple steps using
    temporary variables (t1, t2, t3, ...).
  - Control flow (if/while/for) uses LABELS and GOTO jumps.

TAC INSTRUCTION FORMAT:
  result = arg1 op arg2     (binary operation)
  result = op arg1          (unary operation)
  result = arg1             (copy)
  if_false t1 goto L1       (conditional jump)
  goto L2                   (unconditional jump)
  L1:                       (label)

EXAMPLE:
  Source:   x = a + b * c;
  TAC:
    t1 = b * c
    t2 = a + t1
    x = t2
  
  Source:   if (x < 10) { y = 1; } else { y = 2; }
  TAC:
    t1 = x < 10
    if_false t1 goto L1
    y = 1
    goto L2
    L1:
    y = 2
    L2:
===========================================================================
"""

from parser import (
    Program, VarDeclaration, Assignment, IfStatement, WhileStatement,
    ForStatement, Block, BinaryOp, UnaryOp, Literal, Identifier
)


class TACGenerator:
    """
    Walks the AST and emits Three-Address Code instructions.
    
    Internal state:
      - temp_counter: generates fresh temporary variables (t1, t2, ...)
      - label_counter: generates fresh labels (L1, L2, ...)
      - instructions: the list of TAC instructions (strings)
    """

    def __init__(self):
        self.temp_counter = 0    # Counter for temporary variables
        self.label_counter = 0   # Counter for labels
        self.instructions = []   # The output TAC lines

    # ── Helper: Create a new temporary variable ─────────────────────────

    def new_temp(self):
        """
        Generate a fresh temporary variable name.
        Each call returns: t1, t2, t3, ...
        
        These are the compiler's "scratch" variables for intermediate
        results. They don't exist in the original source code.
        """
        self.temp_counter += 1
        return f"t{self.temp_counter}"

    # ── Helper: Create a new label ──────────────────────────────────────

    def new_label(self):
        """
        Generate a fresh label name: L1, L2, L3, ...
        Labels mark positions in the code for jumps.
        """
        self.label_counter += 1
        return f"L{self.label_counter}"

    # ── Helper: Emit one TAC instruction ────────────────────────────────

    def emit(self, instruction):
        """Add one line of TAC to our instruction list."""
        self.instructions.append(instruction)

    # ═══════════════════════════════════════════════════════════════════
    # MAIN GENERATION — Visitor Pattern (one method per node type)
    # ═══════════════════════════════════════════════════════════════════

    def generate(self, node):
        """
        Main dispatcher. Returns the "place" where the result is stored.
        
        For expressions, this returns a temporary variable name (e.g., "t1").
        For statements, this returns None (statements don't produce values).
        """
        if isinstance(node, Program):
            return self.gen_program(node)
        elif isinstance(node, VarDeclaration):
            return self.gen_var_declaration(node)
        elif isinstance(node, Assignment):
            return self.gen_assignment(node)
        elif isinstance(node, IfStatement):
            return self.gen_if(node)
        elif isinstance(node, WhileStatement):
            return self.gen_while(node)
        elif isinstance(node, ForStatement):
            return self.gen_for(node)
        elif isinstance(node, Block):
            return self.gen_block(node)
        elif isinstance(node, BinaryOp):
            return self.gen_binary_op(node)
        elif isinstance(node, UnaryOp):
            return self.gen_unary_op(node)
        elif isinstance(node, Literal):
            return self.gen_literal(node)
        elif isinstance(node, Identifier):
            return self.gen_identifier(node)
        else:
            raise Exception(f"TAC: Unknown node type {type(node).__name__}")

    # ── Program ─────────────────────────────────────────────────────────

    def gen_program(self, node):
        """Generate TAC for every statement in the program."""
        for stmt in node.statements:
            self.generate(stmt)

    # ── Variable Declaration ────────────────────────────────────────────

    def gen_var_declaration(self, node):
        """
        int x = 10;
        
        TAC Output:
          x = 10
          
        If there's no initializer (int x;), we don't emit anything —
        the variable just exists in the symbol table.
        """
        if node.value is not None:
            # Generate TAC for the initializing expression
            result = self.generate(node.value)
            self.emit(f"{node.name} = {result}")

    # ── Assignment ──────────────────────────────────────────────────────

    def gen_assignment(self, node):
        """
        x = expr;
        
        Generate TAC for the expression, then assign the result to x.
        
        Example: x = a + b * c
        TAC:
          t1 = b * c
          t2 = a + t1
          x = t2
        """
        result = self.generate(node.value)
        self.emit(f"{node.name} = {result}")

    # ── If Statement ────────────────────────────────────────────────────

    def gen_if(self, node):
        """
        if (condition) { body } else { else_body }
        
        TAC Pattern:
          <evaluate condition into tN>
          if_false tN goto L_ELSE       ← jump to else if condition is false
          <if-body TAC>
          goto L_END                    ← skip over else body
          L_ELSE:
          <else-body TAC>               ← (only if else exists)
          L_END:
          
        WITHOUT else:
          <evaluate condition into tN>
          if_false tN goto L_END
          <if-body TAC>
          L_END:
        """
        cond_result = self.generate(node.condition)

        if node.else_body:
            # Has else branch
            label_else = self.new_label()
            label_end = self.new_label()

            self.emit(f"if_false {cond_result} goto {label_else}")
            self.generate(node.if_body)
            self.emit(f"goto {label_end}")
            self.emit(f"{label_else}:")
            self.generate(node.else_body)
            self.emit(f"{label_end}:")
        else:
            # No else branch
            label_end = self.new_label()
            self.emit(f"if_false {cond_result} goto {label_end}")
            self.generate(node.if_body)
            self.emit(f"{label_end}:")

    # ── While Statement ─────────────────────────────────────────────────

    def gen_while(self, node):
        """
        while (condition) { body }
        
        TAC Pattern:
          L_START:                      ← jump back here each iteration
          <evaluate condition into tN>
          if_false tN goto L_END        ← exit loop if condition is false
          <body TAC>
          goto L_START                  ← loop back to re-check condition
          L_END:
          
        This creates the classic loop structure:
          check → body → jump back → check → body → ... → exit
        """
        label_start = self.new_label()
        label_end = self.new_label()

        self.emit(f"{label_start}:")
        cond_result = self.generate(node.condition)
        self.emit(f"if_false {cond_result} goto {label_end}")
        self.generate(node.body)
        self.emit(f"goto {label_start}")
        self.emit(f"{label_end}:")

    # ── For Statement ───────────────────────────────────────────────────

    def gen_for(self, node):
        """
        for (init; condition; update) { body }
        
        A for loop is essentially a while loop with extra parts:
        
        TAC Pattern:
          <init TAC>                    ← e.g., i = 0
          L_START:
          <evaluate condition into tN>  ← e.g., t1 = i < 10
          if_false tN goto L_END
          <body TAC>
          <update TAC>                  ← e.g., i = i + 1
          goto L_START
          L_END:
        """
        label_start = self.new_label()
        label_end = self.new_label()

        # Init
        self.generate(node.init)

        # Loop start
        self.emit(f"{label_start}:")
        cond_result = self.generate(node.condition)
        self.emit(f"if_false {cond_result} goto {label_end}")

        # Body
        self.generate(node.body)

        # Update
        self.generate(node.update)

        # Jump back
        self.emit(f"goto {label_start}")
        self.emit(f"{label_end}:")

    # ── Block ───────────────────────────────────────────────────────────

    def gen_block(self, node):
        """Generate TAC for each statement in the block."""
        for stmt in node.statements:
            self.generate(stmt)

    # ── Binary Operation ────────────────────────────────────────────────

    def gen_binary_op(self, node):
        """
        left OP right
        
        Generate TAC for left, generate TAC for right, then combine.
        
        Example: a + b * c
          First, gen_binary_op is called on the '+' node.
          It calls generate(left) → returns "a"
          It calls generate(right) → which is BinaryOp(*, b, c)
            → gen_binary_op is called on the '*' node
            → returns "b", returns "c"
            → emits "t1 = b * c", returns "t1"
          Now we have left="a", right="t1"
          → emits "t2 = a + t1", returns "t2"
        """
        left_place = self.generate(node.left)
        right_place = self.generate(node.right)
        result = self.new_temp()
        self.emit(f"{result} = {left_place} {node.op} {right_place}")
        return result

    # ── Unary Operation ─────────────────────────────────────────────────

    def gen_unary_op(self, node):
        """
        OP operand → e.g., !flag  or  -x
        
        TAC: t1 = ! flag  OR  t1 = - x
        """
        operand_place = self.generate(node.operand)
        result = self.new_temp()
        self.emit(f"{result} = {node.op} {operand_place}")
        return result

    # ── Literal ─────────────────────────────────────────────────────────

    def gen_literal(self, node):
        """
        A literal value (42, 3.14, 'a') just returns itself.
        No TAC instruction needed — it's a leaf value.
        """
        if node.lit_type == 'char':
            return f"'{node.value}'"
        return str(node.value)

    # ── Identifier ──────────────────────────────────────────────────────

    def gen_identifier(self, node):
        """
        A variable reference just returns the variable name.
        No TAC instruction needed — it's a leaf reference.
        """
        return node.name

    # ── Print Output ────────────────────────────────────────────────────

    def get_tac(self):
        """Return the complete TAC as a single string."""
        return '\n'.join(self.instructions)


# ─── Quick Test ─────────────────────────────────────────────────────────

if __name__ == '__main__':
    from lexer import Lexer
    from parser import Parser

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
    print("TAC GENERATOR OUTPUT")
    print("=" * 50)

    lexer = Lexer(sample)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    ast = parser.parse_program()

    tac_gen = TACGenerator()
    tac_gen.generate(ast)
    print(tac_gen.get_tac())
