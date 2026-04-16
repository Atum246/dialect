"""
Lexer for the Dialect programming language.
Tokenizes .dl source code into a stream of tokens.
"""

from .tokens import Token, TokenType, KEYWORDS, COMPOUND_KEYWORDS


class LexerError(Exception):
    """Lexer error with position info."""
    def __init__(self, message, line, column):
        self.line = line
        self.column = column
        super().__init__(f"Lexer error at line {line}, column {column}: {message}")


class Lexer:
    def __init__(self, source: str, filename: str = "<stdin>"):
        self.source = source
        self.filename = filename
        self.pos = 0
        self.line = 1
        self.column = 1
        self.tokens = []
        self.length = len(source)

    def error(self, message):
        raise LexerError(message, self.line, self.column)

    def peek(self, offset=0):
        """Look ahead without consuming."""
        idx = self.pos + offset
        if idx >= self.length:
            return '\0'
        return self.source[idx]

    def advance(self):
        """Consume and return current character."""
        if self.pos >= self.length:
            return '\0'
        ch = self.source[self.pos]
        self.pos += 1
        if ch == '\n':
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return ch

    def make_token(self, token_type, value, start_line, start_column, raw=""):
        return Token(type=token_type, value=value, line=start_line, column=start_column, raw=raw)

    def skip_whitespace(self):
        """Skip spaces and tabs (not newlines)."""
        while self.pos < self.length and self.source[self.pos] in ' \t\r':
            self.advance()

    def read_string(self, quote_char):
        """Read a quoted string, supporting interpolation."""
        start_line = self.line
        start_col = self.column - 1  # account for the opening quote
        self.advance()  # skip opening quote
        result = []
        raw = [quote_char]

        while self.pos < self.length:
            ch = self.source[self.pos]
            if ch == quote_char:
                self.advance()
                raw.append(quote_char)
                value = ''.join(result)
                return self.make_token(TokenType.STRING, value, start_line, start_col, ''.join(raw))

            if ch == '\\':
                self.advance()
                raw.append('\\')
                esc = self.advance()
                raw.append(esc)
                escape_map = {'n': '\n', 't': '\t', '\\': '\\', '"': '"', "'": "'"}
                result.append(escape_map.get(esc, esc))
                continue

            if ch == '\n':
                self.error("Unterminated string (reached end of line)")

            raw.append(ch)
            result.append(self.advance())

        self.error("Unterminated string (reached end of file)")
        return None

    def read_number(self):
        """Read a number literal (integer or float)."""
        start_line = self.line
        start_col = self.column
        result = []
        is_float = False

        while self.pos < self.length:
            ch = self.source[self.pos]
            if ch.isdigit():
                result.append(self.advance())
            elif ch == '_' and result:
                self.advance()  # skip underscores in numbers (1_000)
            elif ch == '.' and not is_float and self.pos + 1 < self.length and self.source[self.pos + 1].isdigit():
                is_float = True
                result.append(self.advance())
            else:
                break

        value_str = ''.join(result)
        value = float(value_str) if is_float else int(value_str)
        return self.make_token(TokenType.NUMBER, value, start_line, start_col, value_str)

    def read_word(self):
        """Read an identifier or keyword."""
        start_line = self.line
        start_col = self.column
        result = []

        while self.pos < self.length:
            ch = self.source[self.pos]
            if ch.isalnum() or ch == '_':
                result.append(self.advance())
            else:
                break

        word = ''.join(result)
        raw = word

        # Check for boolean keywords
        if word.lower() in ('true', 'yes'):
            return self.make_token(TokenType.BOOLEAN, True, start_line, start_col, raw)
        if word.lower() in ('false', 'no'):
            return self.make_token(TokenType.BOOLEAN, False, start_line, start_col, raw)
        if word.lower() in ('nothing', 'none', 'nil', 'null'):
            return self.make_token(TokenType.NOTHING, None, start_line, start_col, raw)

        # Check keywords (case-insensitive)
        keyword_type = KEYWORDS.get(word.lower())
        if keyword_type:
            return self.make_token(keyword_type, word, start_line, start_col, raw)

        # It's a regular identifier
        return self.make_token(TokenType.IDENTIFIER, word, start_line, start_col, raw)

    def read_line_comment(self):
        """Read a // comment or note: comment."""
        start_line = self.line
        start_col = self.column
        result = []
        while self.pos < self.length and self.source[self.pos] != '\n':
            result.append(self.advance())
        return self.make_token(TokenType.COMMENT, ''.join(result).strip(), start_line, start_col)

    def tokenize(self):
        """Main tokenization loop."""
        while self.pos < self.length:
            self.skip_whitespace()

            if self.pos >= self.length:
                break

            ch = self.source[self.pos]
            start_line = self.line
            start_col = self.column

            # Newlines — significant in Dialect
            if ch == '\n':
                self.advance()
                # Don't emit consecutive newlines or newlines after certain tokens
                if self.tokens and self.tokens[-1].type not in (TokenType.NEWLINE, TokenType.COMMENT):
                    self.tokens.append(self.make_token(TokenType.NEWLINE, '\\n', start_line, start_col))
                continue

            # Comments: // or note:
            if ch == '/' and self.pos + 1 < self.length and self.source[self.pos + 1] == '/':
                self.advance()
                self.advance()
                comment = self.read_line_comment()
                self.tokens.append(comment)
                # Consume the newline after comment if present
                if self.pos < self.length and self.source[self.pos] == '\n':
                    self.advance()
                    if self.tokens and self.tokens[-1].type != TokenType.NEWLINE:
                        self.tokens.append(self.make_token(TokenType.NEWLINE, '\\n', self.line, self.column))
                continue

            # Strings
            if ch in ('"', "'"):
                self.tokens.append(self.read_string(ch))
                continue

            # Numbers
            if ch.isdigit():
                self.tokens.append(self.read_number())
                continue

            # Identifiers and keywords
            if ch.isalpha() or ch == '_':
                self.tokens.append(self.read_word())
                continue

            # Operators and delimiters
            self.advance()

            if ch == '+':
                self.tokens.append(self.make_token(TokenType.PLUS, '+', start_line, start_col))
            elif ch == '-':
                if self.pos < self.length and self.source[self.pos] == '>':
                    self.advance()
                    self.tokens.append(self.make_token(TokenType.ARROW, '->', start_line, start_col))
                else:
                    self.tokens.append(self.make_token(TokenType.MINUS, '-', start_line, start_col))
            elif ch == '*':
                self.tokens.append(self.make_token(TokenType.MULTIPLY, '*', start_line, start_col))
            elif ch == '/':
                self.tokens.append(self.make_token(TokenType.DIVIDE, '/', start_line, start_col))
            elif ch == '%':
                self.tokens.append(self.make_token(TokenType.MODULO, '%', start_line, start_col))
            elif ch == '^':
                self.tokens.append(self.make_token(TokenType.POWER, '^', start_line, start_col))
            elif ch == '=':
                if self.pos < self.length and self.source[self.pos] == '=':
                    self.advance()
                    self.tokens.append(self.make_token(TokenType.EQUALS, '==', start_line, start_col))
                elif self.pos < self.length and self.source[self.pos] == '>':
                    self.advance()
                    self.tokens.append(self.make_token(TokenType.FAT_ARROW, '=>', start_line, start_col))
                else:
                    self.tokens.append(self.make_token(TokenType.ASSIGN, '=', start_line, start_col))
            elif ch == '!':
                if self.pos < self.length and self.source[self.pos] == '=':
                    self.advance()
                    self.tokens.append(self.make_token(TokenType.NOT_EQUALS, '!=', start_line, start_col))
                else:
                    self.tokens.append(self.make_token(TokenType.NOT, '!', start_line, start_col))
            elif ch == '>':
                if self.pos < self.length and self.source[self.pos] == '=':
                    self.advance()
                    self.tokens.append(self.make_token(TokenType.GREATER_EQUAL, '>=', start_line, start_col))
                else:
                    self.tokens.append(self.make_token(TokenType.GREATER_THAN, '>', start_line, start_col))
            elif ch == '<':
                if self.pos < self.length and self.source[self.pos] == '=':
                    self.advance()
                    self.tokens.append(self.make_token(TokenType.LESS_EQUAL, '<=', start_line, start_col))
                else:
                    self.tokens.append(self.make_token(TokenType.LESS_THAN, '<', start_line, start_col))
            elif ch == '(':
                self.tokens.append(self.make_token(TokenType.LPAREN, '(', start_line, start_col))
            elif ch == ')':
                self.tokens.append(self.make_token(TokenType.RPAREN, ')', start_line, start_col))
            elif ch == '[':
                self.tokens.append(self.make_token(TokenType.LBRACKET, '[', start_line, start_col))
            elif ch == ']':
                self.tokens.append(self.make_token(TokenType.RBRACKET, ']', start_line, start_col))
            elif ch == '{':
                self.tokens.append(self.make_token(TokenType.LBRACE, '{', start_line, start_col))
            elif ch == '}':
                self.tokens.append(self.make_token(TokenType.RBRACE, '}', start_line, start_col))
            elif ch == ',':
                self.tokens.append(self.make_token(TokenType.COMMA, ',', start_line, start_col))
            elif ch == '.':
                self.tokens.append(self.make_token(TokenType.DOT, '.', start_line, start_col))
            elif ch == ':':
                self.tokens.append(self.make_token(TokenType.COLON, ':', start_line, start_col))
            elif ch == ';':
                # Semicolons act as newline separators — user can use them instead of newlines
                self.tokens.append(self.make_token(TokenType.NEWLINE, ';', start_line, start_col))
            else:
                raise LexerError(f"Unexpected character: {ch!r}", start_line, start_col)

        # Post-process: resolve compound keywords
        self._resolve_compound_keywords()

        # Ensure file ends with newline token
        if not self.tokens or self.tokens[-1].type != TokenType.NEWLINE:
            self.tokens.append(self.make_token(TokenType.NEWLINE, '\\n', self.line, self.column))

        self.tokens.append(self.make_token(TokenType.EOF, None, self.line, self.column))
        return self.tokens

    def _resolve_compound_keywords(self):
        """Resolve multi-word keywords like 'is not', 'give back', etc."""
        result = []
        i = 0
        while i < len(self.tokens):
            token = self.tokens[i]
            matched = False

            for word_seq, compound_type in COMPOUND_KEYWORDS:
                seq_len = len(word_seq)
                if i + seq_len > len(self.tokens):
                    continue

                match = True
                for j, expected_word in enumerate(word_seq):
                    t = self.tokens[i + j]
                    if t.type not in (TokenType.IS, TokenType.NOT, TokenType.A, TokenType.GREATER_THAN,
                                      TokenType.LESS_THAN, TokenType.EQUAL_TO, TokenType.CAREFUL,
                                      TokenType.WHEN, TokenType.SOMETHING, TokenType.FAILS,
                                      TokenType.RETURN, TokenType.GIVE, TokenType.BRING, TokenType.FIX,
                                      TokenType.DEFINED, TokenType.INHERITS, TokenType.FROM,
                                      TokenType.MAKES, TokenType.NEW, TokenType.A):
                        # Check if it's the right keyword token
                        if t.type.name.lower() != expected_word.lower() and t.value != expected_word:
                            match = False
                            break
                    elif t.value.lower() != expected_word.lower():
                        match = False
                        break

                if match:
                    # Create compound token
                    raw_parts = [self.tokens[i + j].raw or self.tokens[i + j].value for j in range(seq_len)]
                    compound = Token(
                        type=compound_type,
                        value=' '.join(word_seq),
                        line=token.line,
                        column=token.column,
                        raw=' '.join(raw_parts)
                    )
                    result.append(compound)
                    i += seq_len
                    matched = True
                    break

            if not matched:
                result.append(token)
                i += 1

        self.tokens = result


def tokenize(source: str, filename: str = "<stdin>") -> list:
    """Convenience function to tokenize source code."""
    lexer = Lexer(source, filename)
    return lexer.tokenize()
