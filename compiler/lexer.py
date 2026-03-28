"""
===========================================================================
PHASE 1: LEXICAL ANALYSIS (SCANNER / TOKENIZER)
===========================================================================

WHAT IT DOES:
  The Lexer reads the raw source code string CHARACTER BY CHARACTER and
  groups characters into meaningful chunks called "Tokens".

  Think of it like reading an English sentence:
    "The cat sat" → ["The", "cat", "sat"]  (words)
  
  For code:
    "int x = 10;" → [KEYWORD:int, ID:x, OP:=, INT:10, PUNCT:;]

HOW IT WORKS:
  1. Start at position 0 of the source string.
  2. Look at the current character.
  3. Decide what kind of token it starts:
     - Letter? → Could be a keyword or identifier (variable name)
     - Digit?  → It's a number literal
     - Quote?  → It's a character literal
     - Symbol? → It's an operator or punctuation
  4. Consume all characters that belong to this token.
  5. Create a Token object and add it to the list.
  6. Repeat until end of file.
===========================================================================
"""


# These are just string labels so we can identify what kind of token we have.

KEYWORD     = 'KEYWORD'       # Reserved words: int, float, if, else, while, for, return, char
IDENTIFIER  = 'IDENTIFIER'    # Variable names: x, count, myVar
INTEGER     = 'INTEGER'       # Whole numbers: 0, 42, 100
FLOAT_LIT   = 'FLOAT_LIT'    # Decimal numbers: 3.14, 0.5
CHAR_LIT    = 'CHAR_LIT'     # Single characters in quotes: 'a', 'Z'
OPERATOR    = 'OPERATOR'      # Math/logic symbols: +, -, ==, !=, &&
PUNCTUATION = 'PUNCTUATION'   # Structural symbols: {, }, (, ), ;, ,
EOF         = 'EOF'           # Special marker: "we've reached the end of the file"


# ─── The list of reserved keywords in our C subset ──────────────────────
# When we see a word like "int", we must NOT treat it as a variable name.
# We check against this set to decide: is it a KEYWORD or an IDENTIFIER?

KEYWORDS = {'int', 'float', 'char', 'if', 'else', 'while', 'for', 'return'}


# ─── Token Class ────────────────────────────────────────────────────────
# A Token is a simple container that holds:
#   - type  : what kind of token (KEYWORD, IDENTIFIER, etc.)
#   - value : the actual text ("int", "x", "10", "+")
#   - line  : which line number it appeared on (for error messages)

class Token:
    def __init__(self, type, value, line):
        self.type = type
        self.value = value
        self.line = line

    def __repr__(self):
        """This controls how the token prints. Makes debugging easy."""
        return f'Token({self.type}, {self.value!r}, line={self.line})'


# ─── Lexer Class ────────────────────────────────────────────────────────

class Lexer:
    """
    The Lexer (also called Scanner or Tokenizer) converts a raw source
    code string into a list of Token objects.

    Usage:
        lexer = Lexer("int x = 10;")
        tokens = lexer.tokenize()
        # tokens → [Token(KEYWORD, 'int', 1), Token(IDENTIFIER, 'x', 1), ...]
    """

    def __init__(self, source_code):
        self.source = source_code   # The entire source code as one string
        self.pos = 0                # Current position (index) in the string
        self.line = 1               # Current line number (starts at 1)

    # ── Helper Methods ──────────────────────────────────────────────────

    def current_char(self):
        """Return the character at the current position, or None if at end."""
        if self.pos < len(self.source):
            return self.source[self.pos]
        return None

    def peek(self):
        """Look at the NEXT character without consuming the current one.
        This is crucial for recognizing two-character tokens like '==' or '&&'.
        """
        if self.pos + 1 < len(self.source):
            return self.source[self.pos + 1]
        return None

    def advance(self):
        """Move forward by one character. If we cross a newline, bump line count."""
        if self.current_char() == '\n':
            self.line += 1
        self.pos += 1

    # ── Skip Whitespace & Comments ──────────────────────────────────────

    def skip_whitespace_and_comments(self):
        """
        Skip over spaces, tabs, newlines, and single-line comments (//).
        
        WHY: Whitespace and comments are not meaningful tokens.
             We need to ignore them but still track line numbers.
        """
        while self.current_char() is not None:
            # Skip whitespace characters
            if self.current_char() in ' \t\n\r':
                self.advance()

            # Skip single-line comments: // ... until end of line
            elif self.current_char() == '/' and self.peek() == '/':
                while self.current_char() is not None and self.current_char() != '\n':
                    self.advance()

            # Skip block comments: /* ... */
            elif self.current_char() == '/' and self.peek() == '*':
                self.advance()  # skip /
                self.advance()  # skip *
                while self.current_char() is not None:
                    if self.current_char() == '*' and self.peek() == '/':
                        self.advance()  # skip *
                        self.advance()  # skip /
                        break
                    self.advance()

            else:
                break  # Not whitespace or comment, stop skipping

    # ── Read a Number (Integer or Float) ────────────────────────────────

    def read_number(self):
        """
        Read a sequence of digits, possibly with one decimal point.
        
        HOW:
          - Start collecting digits: "123"
          - If we see a '.', it becomes a float: "123.45"
          - If no '.', it's an integer: "123"
        """
        result = ''
        has_dot = False

        while self.current_char() is not None and (self.current_char().isdigit() or self.current_char() == '.'):
            if self.current_char() == '.':
                if has_dot:
                    break  # Two dots? Stop — that's an error or separate token.
                has_dot = True
            result += self.current_char()
            self.advance()

        if has_dot:
            return Token(FLOAT_LIT, float(result), self.line)
        else:
            return Token(INTEGER, int(result), self.line)

    # ── Read a Word (Keyword or Identifier) ─────────────────────────────

    def read_word(self):
        """
        Read a sequence of letters, digits, and underscores.
        Then check: is it a reserved keyword or a user-defined identifier?
        
        Examples:
          "int"    → KEYWORD
          "myVar"  → IDENTIFIER
          "x1"     → IDENTIFIER
          "while"  → KEYWORD
        """
        result = ''
        while self.current_char() is not None and (self.current_char().isalnum() or self.current_char() == '_'):
            result += self.current_char()
            self.advance()

        # Check if the word is a keyword
        if result in KEYWORDS:
            return Token(KEYWORD, result, self.line)
        else:
            return Token(IDENTIFIER, result, self.line)

    # ── Read a Character Literal ────────────────────────────────────────

    def read_char_literal(self):
        """
        Read a single character between single quotes: 'a', 'Z', '9'
        
        Process:
          1. Skip the opening quote '
          2. Read the character inside
          3. Skip the closing quote '
        """
        self.advance()  # skip opening '
        
        if self.current_char() is None:
            raise SyntaxError(f"Line {self.line}: Unterminated character literal")
        
        char_value = self.current_char()
        self.advance()  # skip the character
        
        if self.current_char() != "'":
            raise SyntaxError(f"Line {self.line}: Expected closing quote for character literal")
        self.advance()  # skip closing '
        
        return Token(CHAR_LIT, char_value, self.line)

    # ── Main Tokenize Method ────────────────────────────────────────────

    def tokenize(self):
        """
        The main loop. This is where everything comes together.
        
        ALGORITHM:
          while not at end of source:
            1. Skip whitespace & comments
            2. Look at current character
            3. Decide what kind of token it starts
            4. Call the appropriate read_xxx() method
            5. Append the resulting Token to our list
          Append an EOF token at the end.
        """
        tokens = []

        while self.current_char() is not None:
            self.skip_whitespace_and_comments()

            # After skipping, we might be at the end
            if self.current_char() is None:
                break

            char = self.current_char()

            # ── CASE 1: Number ──────────────────────────────────────
            # If it starts with a digit, it's a number literal.
            if char.isdigit():
                tokens.append(self.read_number())

            # ── CASE 2: Word (keyword or identifier) ────────────────
            # If it starts with a letter or underscore, it's a word.
            elif char.isalpha() or char == '_':
                tokens.append(self.read_word())

            # ── CASE 3: Character literal ────────────────────────────
            # Single quote starts a char literal: 'a'
            elif char == "'":
                tokens.append(self.read_char_literal())

            # ── CASE 4: Two-character operators ──────────────────────
            # We must check two-char operators BEFORE single-char ones.
            # Otherwise '==' would be tokenized as '=' followed by '='.
            elif char == '=' and self.peek() == '=':
                tokens.append(Token(OPERATOR, '==', self.line))
                self.advance(); self.advance()

            elif char == '!' and self.peek() == '=':
                tokens.append(Token(OPERATOR, '!=', self.line))
                self.advance(); self.advance()

            elif char == '<' and self.peek() == '=':
                tokens.append(Token(OPERATOR, '<=', self.line))
                self.advance(); self.advance()

            elif char == '>' and self.peek() == '=':
                tokens.append(Token(OPERATOR, '>=', self.line))
                self.advance(); self.advance()

            elif char == '&' and self.peek() == '&':
                tokens.append(Token(OPERATOR, '&&', self.line))
                self.advance(); self.advance()

            elif char == '|' and self.peek() == '|':
                tokens.append(Token(OPERATOR, '||', self.line))
                self.advance(); self.advance()

            # ── CASE 5: Single-character operators ───────────────────
            elif char in '+-*/%=<>!':
                tokens.append(Token(OPERATOR, char, self.line))
                self.advance()

            # ── CASE 6: Punctuation ──────────────────────────────────
            elif char in '{}();,':
                tokens.append(Token(PUNCTUATION, char, self.line))
                self.advance()

            # ── CASE 7: Unknown character ────────────────────────────
            else:
                raise SyntaxError(f"Line {self.line}: Unexpected character '{char}'")

        # Add the End-Of-File marker
        tokens.append(Token(EOF, None, self.line))
        return tokens


# ─── Quick Test ─────────────────────────────────────────────────────────
# Run this file directly to see the lexer in action:
#   python3 lexer.py

if __name__ == '__main__':
    sample = """
    int x = 10;
    float y = 3.14;
    if (x >= 5) {
        y = y + 1.0;
    } else {
        y = 0.0;
    }
    """
    lexer = Lexer(sample)
    tokens = lexer.tokenize()
    print("=" * 50)
    print("LEXER OUTPUT — Token List")
    print("=" * 50)
    for tok in tokens:
        print(f"  {tok}")
