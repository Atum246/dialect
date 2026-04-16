"""
Parser for the Dialect programming language.
Converts token streams into an Abstract Syntax Tree.
"""

from .tokens import TokenType, Token
from .ast_nodes import *


class ParserError(Exception):
    """Parser error with position info."""
    def __init__(self, message, line, column):
        self.line = line
        self.column = column
        super().__init__(f"Parse error at line {line}, column {column}: {message}")


class Parser:
    def __init__(self, tokens, filename="<stdin>"):
        self.tokens = tokens
        self.filename = filename
        self.pos = 0
        self.length = len(tokens)

    def error(self, message):
        token = self.current()
        raise ParserError(message, token.line, token.column)

    def current(self):
        if self.pos >= self.length:
            return self.tokens[-1]  # EOF
        return self.tokens[self.pos]

    def peek(self, offset=1):
        idx = self.pos + offset
        if idx >= self.length:
            return self.tokens[-1]
        return self.tokens[idx]

    def advance(self):
        token = self.current()
        self.pos += 1
        return token

    def expect(self, token_type, message=None):
        token = self.current()
        if token.type != token_type:
            msg = message or f"Expected {token_type.name}, got {token.type.name} ({token.value!r})"
            self.error(msg)
        return self.advance()

    def match(self, *token_types):
        """Check if current token matches any of the given types."""
        return self.current().type in token_types

    def skip_newlines(self):
        while self.match(TokenType.NEWLINE, TokenType.COMMENT):
            self.advance()

    def at_end(self):
        return self.match(TokenType.EOF)

    # ─── Main Entry ───

    def parse(self):
        """Parse the entire program."""
        statements = []
        self.skip_newlines()
        while not self.at_end():
            stmt = self.parse_statement()
            if stmt:
                statements.append(stmt)
            self.skip_newlines()
        return Program(statements)

    # ─── Statement Parsing ───

    def parse_statement(self):
        """Parse a single statement."""
        self.skip_newlines()
        if self.at_end():
            return None

        # Skip comments
        while self.match(TokenType.COMMENT):
            self.advance()
            self.skip_newlines()
        if self.at_end():
            return None

        token = self.current()

        # Variable declarations
        if token.type == TokenType.SET:
            return self.parse_set_declaration()
        if token.type == TokenType.FIX:
            return self.parse_fix_declaration()
        if token.type == TokenType.THE:
            return self.parse_the_declaration()

        # Output
        if token.type in (TokenType.SAY, TokenType.SHOW):
            return self.parse_say_statement()

        # Input
        if token.type == TokenType.ASK:
            return self.parse_ask_statement()

        # Control flow
        if token.type == TokenType.IF:
            return self.parse_if_statement()
        if token.type == TokenType.WHILE:
            return self.parse_while_statement()
        if token.type == TokenType.FOR:
            return self.parse_for_statement()
        if token.type == TokenType.REPEAT:
            return self.parse_repeat_statement()

        # Jump statements
        if token.type == TokenType.RETURN:
            return self.parse_return_statement()
        if token.type == TokenType.GIVE:
            return self.parse_give_back()
        if token.type == TokenType.STOP:
            self.advance()
            self.skip_optional_comma()
            return StopStatement(line=token.line, col=token.column)
        if token.type == TokenType.SKIP:
            self.advance()
            self.skip_optional_comma()
            return SkipStatement(line=token.line, col=token.column)

        # Error handling
        if token.type == TokenType.CAREFUL:
            return self.parse_try_catch()
        if token.type == TokenType.THROW:
            return self.parse_throw()

        # Functions
        if token.type == TokenType.TO:
            return self.parse_function_def()

        # Classes
        if token.type == TokenType.CLASS:
            return self.parse_class_def()
        if token.type == TokenType.A and self.peek().type == TokenType.IDENTIFIER:
            # Check if this is a class definition: "a Dog is defined as:"
            look_ahead = self.look_ahead_for_class()
            if look_ahead:
                return self.parse_class_def()

        # Imports
        if token.type in (TokenType.USE, TokenType.BRING, TokenType.LOAD):
            return self.parse_import()

        # File I/O
        if token.type == TokenType.READ:
            return self.parse_file_read()
        if token.type in (TokenType.WRITE, TokenType.APPEND):
            return self.parse_file_write()

        # Fallback: expression statement
        return self.parse_expression_statement()

    def look_ahead_for_class(self):
        """Look ahead to see if this is a class definition."""
        i = self.pos
        # Skip 'a' / 'an'
        i += 1
        if i >= self.length:
            return False
        # Check for identifier
        if self.tokens[i].type != TokenType.IDENTIFIER:
            return False
        i += 1
        if i >= self.length:
            return False
        # Check for 'is defined as' or 'inherits from'
        if self.tokens[i].type in (TokenType.DEFINED, TokenType.INHERITS, TokenType.IS):
            return True
        return False

    def parse_set_declaration(self):
        """set x to 5 / set x to a number (type annotation) / set this.name to value"""
        token = self.advance()  # consume 'set'

        # Handle set this.name / set self.name
        if self.match(TokenType.THIS, TokenType.SELF):
            self_ref = self.advance()
            self.expect(TokenType.DOT, "Expected '.' after 'this'/'self'")
            prop = self.expect(TokenType.IDENTIFIER, "Expected property name").value
            target = SelfReference(prop, line=self_ref.line, col=self_ref.column)
            self.expect(TokenType.TO, "Expected 'to' after property name")
            value = self.parse_expression()
            self.skip_optional_comma()
            return Assignment(target, value, line=token.line, col=token.column)

        # Handle set obj.prop or set obj[key]
        if self.match(TokenType.IDENTIFIER):
            peek_pos = self.pos
            name_token = self.advance()
            if self.match(TokenType.DOT):
                self.advance()
                prop = self.expect(TokenType.IDENTIFIER, "Expected property name").value
                target = PropertyAccess(Identifier(name_token.value, name_token.line, name_token.column), prop, line=name_token.line, col=name_token.column)
                self.expect(TokenType.TO, "Expected 'to' after property name")
                value = self.parse_expression()
                self.skip_optional_comma()
                return Assignment(target, value, line=token.line, col=token.column)
            elif self.match(TokenType.LBRACKET):
                self.advance()
                index = self.parse_expression()
                self.expect(TokenType.RBRACKET, "Expected ']' after index")
                target = IndexAccess(Identifier(name_token.value, name_token.line, name_token.column), index, line=name_token.line, col=name_token.column)
                self.expect(TokenType.TO, "Expected 'to' after index")
                value = self.parse_expression()
                self.skip_optional_comma()
                return Assignment(target, value, line=token.line, col=token.column)
            # Backtrack — it's a normal variable declaration
            self.pos = peek_pos

        # Accept identifier or common keyword used as variable name
        if self.match(TokenType.IDENTIFIER):
            name = self.advance().value
        elif self.match(TokenType.A):
            name = self.advance().value.lower()
        else:
            self.error("Expected variable name after 'set'")

        type_hint = None
        value = None

        self.expect(TokenType.TO, "Expected 'to' after variable name")

        # Check for type annotation: set x to a number
        if self.match(TokenType.A):
            self.advance()
            type_name = self.expect(TokenType.IDENTIFIER, "Expected type name").value
            type_hint = type_name
            # If followed by assignment, parse value
            if self.match(TokenType.ASSIGN):
                self.advance()
                value = self.parse_expression()
            elif self.match(TokenType.ASSIGN):
                self.advance()
                value = self.parse_expression()
        else:
            value = self.parse_expression()

        self.skip_optional_comma()
        return VarDeclaration(name, value, is_constant=False, type_hint=type_hint, line=token.line, col=token.column)

    def parse_fix_declaration(self):
        """fix pi to 3.14"""
        token = self.advance()  # consume 'fix'
        name = self.expect(TokenType.IDENTIFIER, "Expected constant name after 'fix'").value
        self.expect(TokenType.TO, "Expected 'to' after constant name")
        value = self.parse_expression()
        self.skip_optional_comma()
        return VarDeclaration(name, value, is_constant=True, line=token.line, col=token.column)

    def parse_the_declaration(self):
        """the name is "John" / the score is 10"""
        token = self.advance()  # consume 'the'
        name = self.expect(TokenType.IDENTIFIER, "Expected variable name after 'the'").value

        type_hint = None
        value = None

        if self.match(TokenType.IS_A):
            self.advance()
            type_name = self.expect(TokenType.IDENTIFIER, "Expected type name").value
            type_hint = type_name
            if self.match(TokenType.ASSIGN):
                self.advance()
                value = self.parse_expression()
        elif self.match(TokenType.IS_NOT):
            # This is a comparison, not a declaration — backtrack
            self.pos -= 1  # put 'the' back
            return self.parse_expression_statement()
        elif self.match(TokenType.IS):
            self.advance()
            if self.match(TokenType.A):
                self.advance()
                type_name = self.expect(TokenType.IDENTIFIER, "Expected type name").value
                type_hint = type_name
                if self.match(TokenType.ASSIGN):
                    self.advance()
                    value = self.parse_expression()
            elif self.match(TokenType.DEFINED):
                # This is a class definition, backtrack
                self.pos -= 2  # put 'the name' back
                return self.parse_expression_statement()
            else:
                value = self.parse_expression()
        else:
            self.error(f"Expected 'is' after 'the {name}'")

        self.skip_optional_comma()
        return VarDeclaration(name, value, is_constant=False, type_hint=type_hint, line=token.line, col=token.column)

    def parse_say_statement(self):
        """say "hello" / show the result"""
        token = self.advance()  # consume 'say' or 'show'
        expr = self.parse_expression()
        self.skip_optional_comma()
        return SayStatement(expr, line=token.line, col=token.column)

    def parse_ask_statement(self):
        """ask "What is your name? " for name"""
        token = self.advance()  # consume 'ask'
        prompt = self.parse_expression()
        self.expect(TokenType.FOR, "Expected 'for' after prompt in ask statement")
        variable = self.expect(TokenType.IDENTIFIER, "Expected variable name after 'for'").value
        self.skip_optional_comma()
        return AskStatement(prompt, variable, line=token.line, col=token.column)

    def parse_if_statement(self):
        """if condition, then ... / if condition ... otherwise ..."""
        token = self.advance()  # consume 'if'
        condition = self.parse_expression()

        # Skip optional comma before 'then' or body
        self.skip_optional_comma()

        # Optional 'then'
        if self.match(TokenType.THEN):
            self.advance()

        self.skip_newlines()

        then_body = self.parse_block(stop_on=[TokenType.OTHERWISE, TokenType.DONE, TokenType.EOF])

        else_body = None
        if self.match(TokenType.OTHERWISE):
            self.advance()
            # Handle 'otherwise if' chains
            if self.match(TokenType.IF):
                else_body = [self.parse_if_statement()]
            else:
                self.skip_optional_comma()
                self.skip_newlines()
                else_body = self.parse_block(stop_on=[TokenType.DONE, TokenType.EOF])

        # Consume optional 'done'
        if self.match(TokenType.DONE):
            self.advance()

        return IfStatement(condition, then_body, else_body, line=token.line, col=token.column)

    def parse_while_statement(self):
        """while condition, do ... done"""
        token = self.advance()  # consume 'while'
        condition = self.parse_expression()
        if self.match(TokenType.COMMA):
            self.advance()
        if self.match(TokenType.DO):
            self.advance()
        self.skip_newlines()
        body = self.parse_block(stop_on=[TokenType.DONE])
        if self.match(TokenType.DONE):
            self.advance()
        return WhileStatement(condition, body, line=token.line, col=token.column)

    def parse_for_statement(self):
        """for each item in list, do ... done"""
        token = self.advance()  # consume 'for'

        if self.match(TokenType.EACH):
            self.advance()

        variable = self.expect(TokenType.IDENTIFIER, "Expected variable name in for loop").value

        if self.match(TokenType.IN):
            self.advance()
        elif self.match(TokenType.OF):
            self.advance()
        else:
            self.error("Expected 'in' or 'of' after loop variable")

        iterable = self.parse_expression()

        if self.match(TokenType.COMMA):
            self.advance()
        if self.match(TokenType.DO):
            self.advance()
        self.skip_newlines()
        body = self.parse_block(stop_on=[TokenType.DONE])
        if self.match(TokenType.DONE):
            self.advance()
        return ForEachStatement(variable, iterable, body, line=token.line, col=token.column)

    def parse_repeat_statement(self):
        """repeat 5 times, do ... done"""
        token = self.advance()  # consume 'repeat'
        count = self.parse_expression()
        if self.match(TokenType.TIMES):
            self.advance()
        if self.match(TokenType.COMMA):
            self.advance()
        if self.match(TokenType.DO):
            self.advance()
        self.skip_newlines()
        body = self.parse_block(stop_on=[TokenType.DONE])
        if self.match(TokenType.DONE):
            self.advance()
        return RepeatStatement(count, body, line=token.line, col=token.column)

    def parse_return_statement(self):
        """return expr"""
        token = self.advance()
        value = None
        if not self.match(TokenType.NEWLINE, TokenType.EOF, TokenType.DONE, TokenType.OTHERWISE):
            value = self.parse_expression()
        self.skip_optional_comma()
        return ReturnStatement(value, line=token.line, col=token.column)

    def parse_give_back(self):
        """give back expr"""
        token = self.advance()  # consume 'give'
        if self.match(TokenType.BACK):
            self.advance()
        value = self.parse_expression()
        self.skip_optional_comma()
        return ReturnStatement(value, line=token.line, col=token.column)

    def parse_try_catch(self):
        """be careful when: ... if something fails as e: ..."""
        token = self.advance()  # consume 'be'
        # Skip 'careful when'
        if self.match(TokenType.WHEN):
            self.advance()
        if self.match(TokenType.COLON):
            self.advance()

        self.skip_newlines()
        try_body = self.parse_block(stop_on=[TokenType.FAILS, TokenType.EOF])

        catch_var = None
        catch_body = []

        if self.match(TokenType.FAILS):
            self.advance()
            if self.match(TokenType.AS):
                self.advance()
                catch_var = self.expect(TokenType.IDENTIFIER, "Expected error variable name").value
            if self.match(TokenType.COLON):
                self.advance()
            self.skip_newlines()
            catch_body = self.parse_block(stop_on=[TokenType.DONE, TokenType.EOF])

        # Consume optional 'done'
        if self.match(TokenType.DONE):
            self.advance()

        return TryCatchStatement(try_body, catch_var, catch_body, line=token.line, col=token.column)

    def parse_throw(self):
        """throw "error message" """
        token = self.advance()
        expr = self.parse_expression()
        self.skip_optional_comma()
        return ThrowStatement(expr, line=token.line, col=token.column)

    def parse_function_def(self):
        """to greet(name, age) do ... done"""
        token = self.advance()  # consume 'to'
        name = self.expect(TokenType.IDENTIFIER, "Expected function name").value

        params = []
        if self.match(TokenType.LPAREN):
            self.advance()
            while not self.match(TokenType.RPAREN) and not self.at_end():
                # Accept identifiers and common keyword tokens used as param names (a, an, etc.)
                param_token = self.current()
                if param_token.type == TokenType.IDENTIFIER:
                    param_name = self.advance().value
                elif param_token.type in (TokenType.A, TokenType.SET, TokenType.TO,
                                           TokenType.IF, TokenType.FOR, TokenType.WHILE,
                                           TokenType.READ, TokenType.WRITE, TokenType.USE,
                                           TokenType.SAY, TokenType.ASK, TokenType.NEW):
                    param_name = self.advance().value.lower()
                else:
                    self.error("Expected parameter name")
                default_val = None
                type_hint = None
                if self.match(TokenType.ASSIGN):
                    self.advance()
                    default_val = self.parse_expression()
                if self.match(TokenType.AS, TokenType.COLON):
                    self.advance()
                    type_hint = self.expect(TokenType.IDENTIFIER, "Expected type name").value
                params.append((param_name, default_val, type_hint))
                if self.match(TokenType.COMMA):
                    self.advance()
            self.expect(TokenType.RPAREN, "Expected ')' after parameters")
        elif self.match(TokenType.IDENTIFIER):
            # Simple single param without parens: to greet name do
            param_name = self.advance().value
            params.append((param_name, None, None))

        if self.match(TokenType.COMMA):
            self.advance()
        if self.match(TokenType.DO):
            self.advance()

        self.skip_newlines()
        body = self.parse_block(stop_on=[TokenType.DONE])
        if self.match(TokenType.DONE):
            self.advance()

        return FunctionDef(name, params, body, line=token.line, col=token.column)

    def parse_class_def(self):
        """a Dog is defined as: ... done / a Dog inherits from Animal: ... done"""
        token = self.current()

        # Handle "a Dog is defined as:" pattern
        if self.match(TokenType.A):
            self.advance()
        elif self.match(TokenType.CLASS):
            self.advance()

        name = self.expect(TokenType.IDENTIFIER, "Expected class name").value

        parent_class = None
        if self.match(TokenType.INHERITS):
            self.advance()
            if self.match(TokenType.FROM):
                self.advance()
            parent_class = self.expect(TokenType.IDENTIFIER, "Expected parent class name").value
        elif self.match(TokenType.IS):
            self.advance()
            if self.match(TokenType.A):
                self.advance()
            if self.match(TokenType.DEFINED):
                self.advance()
                if self.match(TokenType.AS):
                    self.advance()

        if self.match(TokenType.COLON):
            self.advance()

        self.skip_newlines()

        properties = []
        methods = []
        constructor = None

        # Parse class body
        while not self.match(TokenType.DONE, TokenType.EOF):
            if self.match(TokenType.HAS):
                self.advance()
                if self.match(TokenType.COLON):
                    self.advance()
                self.skip_newlines()
                while not self.match(TokenType.CAN, TokenType.TO, TokenType.DONE, TokenType.EOF, TokenType.HAS):
                    if self.match(TokenType.NEWLINE):
                        self.advance()
                        continue
                    prop_name = self.expect(TokenType.IDENTIFIER, "Expected property name").value
                    default_val = NothingLiteral(line=token.line, col=token.column)
                    if self.match(TokenType.ASSIGN):
                        self.advance()
                        default_val = self.parse_expression()
                    properties.append((prop_name, default_val))
                    if self.match(TokenType.COMMA):
                        self.advance()
                    self.skip_newlines()

            elif self.match(TokenType.CAN):
                self.advance()
                if self.match(TokenType.COLON):
                    self.advance()
                self.skip_newlines()
                while not self.match(TokenType.HAS, TokenType.TO, TokenType.DONE, TokenType.EOF, TokenType.CAN):
                    if self.match(TokenType.NEWLINE):
                        self.advance()
                        continue
                    self.skip_newlines()
                    if self.match(TokenType.TO):
                        methods.append(self.parse_function_def())
                    else:
                        break

            elif self.match(TokenType.TO):
                method = self.parse_function_def()
                if method.name in ('__init__', 'init', 'initialize', 'create', 'setup'):
                    constructor = method
                else:
                    methods.append(method)

            elif self.match(TokenType.NEWLINE):
                self.advance()
            else:
                # Unknown token in class body — skip
                self.advance()

        if self.match(TokenType.DONE):
            self.advance()

        return ClassDef(name, parent_class, properties, methods, constructor, line=token.line, col=token.column)

    def parse_import(self):
        """use "math" / bring in "json" / load "web" as web_tools"""
        token = self.advance()  # consume 'use'/'bring'/'load'
        if token.type == TokenType.BRING:
            if self.match(TokenType.INTO, TokenType.IN):
                self.advance()

        module_name = None
        if self.match(TokenType.STRING):
            module_name = self.advance().value
        elif self.match(TokenType.IDENTIFIER):
            module_name = self.advance().value
        else:
            self.error("Expected module name after import keyword")

        alias = None
        if self.match(TokenType.AS):
            self.advance()
            alias = self.expect(TokenType.IDENTIFIER, "Expected alias name").value

        self.skip_optional_comma()
        return ImportStatement(module_name, alias, line=token.line, col=token.column)

    def parse_file_read(self):
        """read from "file.txt" / read from "file.txt" into content"""
        token = self.advance()  # consume 'read'
        if self.match(TokenType.FROM):
            self.advance()
        path = self.parse_expression()
        variable = None
        if self.match(TokenType.INTO):
            self.advance()
            variable = self.expect(TokenType.IDENTIFIER, "Expected variable name").value
        self.skip_optional_comma()
        return FileReadStatement(path, variable, line=token.line, col=token.column)

    def parse_file_write(self):
        """write "data" to "file.txt" / append "data" to "file.txt" """
        token = self.advance()  # consume 'write'/'append'
        append = token.type == TokenType.APPEND
        data = self.parse_expression()
        if self.match(TokenType.TO):
            self.advance()
        path = self.parse_expression()
        self.skip_optional_comma()
        return FileWriteStatement(data, path, append, line=token.line, col=token.column)

    def parse_expression_statement(self):
        """Expression used as a statement (including assignments)."""
        token = self.current()
        expr = self.parse_expression()

        # Check if this is an assignment: x = 5
        if self.match(TokenType.ASSIGN) and isinstance(expr, Identifier):
            self.advance()
            value = self.parse_expression()
            self.skip_optional_comma()
            return Assignment(expr, value, line=token.line, col=token.column)

        # Check for property assignment: x.name = value
        if self.match(TokenType.ASSIGN) and isinstance(expr, (PropertyAccess, IndexAccess)):
            self.advance()
            value = self.parse_expression()
            self.skip_optional_comma()
            return Assignment(expr, value, line=token.line, col=token.column)

        self.skip_optional_comma()
        return ExpressionStatement(expr, line=token.line, col=token.column)

    # ─── Block Parsing ───

    def parse_block(self, stop_on=None):
        """Parse a block of statements until we hit a stop token or EOF."""
        if stop_on is None:
            stop_on = [TokenType.EOF]
        statements = []
        self.skip_newlines()
        while not self.at_end() and not self.match(*stop_on):
            stmt = self.parse_statement()
            if stmt:
                statements.append(stmt)
            self.skip_newlines()
        return statements

    # ─── Expression Parsing (Pratt Parser) ───

    def parse_expression(self):
        return self.parse_or()

    def parse_or(self):
        left = self.parse_and()
        while self.match(TokenType.OR):
            op = self.advance()
            right = self.parse_and()
            left = BinaryOp(left, 'or', right, line=op.line, col=op.column)
        return left

    def parse_and(self):
        left = self.parse_not()
        while self.match(TokenType.AND):
            op = self.advance()
            right = self.parse_not()
            left = BinaryOp(left, 'and', right, line=op.line, col=op.column)
        return left

    def parse_not(self):
        if self.match(TokenType.NOT):
            op = self.advance()
            operand = self.parse_not()
            return UnaryOp('not', operand, line=op.line, col=op.column)
        return self.parse_comparison()

    def parse_comparison(self):
        left = self.parse_addition()

        while self.match(TokenType.EQUALS, TokenType.NOT_EQUALS, TokenType.GREATER_THAN,
                          TokenType.LESS_THAN, TokenType.GREATER_EQUAL, TokenType.LESS_EQUAL,
                          TokenType.EQUAL_TO, TokenType.IS, TokenType.IS_NOT,
                          TokenType.IS_GREATER, TokenType.IS_LESS, TokenType.CONTAINS):

            token = self.current()

            if token.type == TokenType.EQUALS:
                self.advance()
                right = self.parse_addition()
                left = BinaryOp(left, '==', right, line=token.line, col=token.column)
            elif token.type == TokenType.NOT_EQUALS:
                self.advance()
                right = self.parse_addition()
                left = BinaryOp(left, '!=', right, line=token.line, col=token.column)
            elif token.type == TokenType.GREATER_THAN:
                self.advance()
                right = self.parse_addition()
                left = BinaryOp(left, '>', right, line=token.line, col=token.column)
            elif token.type == TokenType.LESS_THAN:
                self.advance()
                right = self.parse_addition()
                left = BinaryOp(left, '<', right, line=token.line, col=token.column)
            elif token.type == TokenType.GREATER_EQUAL:
                self.advance()
                right = self.parse_addition()
                left = BinaryOp(left, '>=', right, line=token.line, col=token.column)
            elif token.type == TokenType.LESS_EQUAL:
                self.advance()
                right = self.parse_addition()
                left = BinaryOp(left, '<=', right, line=token.line, col=token.column)
            elif token.type == TokenType.EQUAL_TO:
                self.advance()
                right = self.parse_addition()
                left = BinaryOp(left, '==', right, line=token.line, col=token.column)
            elif token.type == TokenType.IS:
                self.advance()
                if self.match(TokenType.NOT):
                    self.advance()
                    right = self.parse_addition()
                    left = BinaryOp(left, '!=', right, line=token.line, col=token.column)
                elif self.match(TokenType.GREATER_THAN):
                    self.advance()
                    right = self.parse_addition()
                    left = BinaryOp(left, '>', right, line=token.line, col=token.column)
                elif self.match(TokenType.LESS_THAN):
                    self.advance()
                    right = self.parse_addition()
                    left = BinaryOp(left, '<', right, line=token.line, col=token.column)
                else:
                    right = self.parse_addition()
                    left = BinaryOp(left, '==', right, line=token.line, col=token.column)
            elif token.type == TokenType.IS_NOT:
                self.advance()
                right = self.parse_addition()
                left = BinaryOp(left, '!=', right, line=token.line, col=token.column)
            elif token.type == TokenType.IS_GREATER:
                self.advance()
                right = self.parse_addition()
                left = BinaryOp(left, '>', right, line=token.line, col=token.column)
            elif token.type == TokenType.IS_LESS:
                self.advance()
                right = self.parse_addition()
                left = BinaryOp(left, '<', right, line=token.line, col=token.column)
            elif token.type == TokenType.CONTAINS:
                self.advance()
                right = self.parse_addition()
                left = BinaryOp(left, 'contains', right, line=token.line, col=token.column)

        return left

    def parse_addition(self):
        left = self.parse_multiplication()
        while self.match(TokenType.PLUS, TokenType.MINUS):
            op = self.advance()
            op_str = '+' if op.type == TokenType.PLUS else '-'
            right = self.parse_multiplication()
            left = BinaryOp(left, op_str, right, line=op.line, col=op.column)
        return left

    def parse_multiplication(self):
        left = self.parse_power()
        while self.match(TokenType.MULTIPLY, TokenType.DIVIDE, TokenType.MODULO):
            op = self.advance()
            if op.type == TokenType.MULTIPLY:
                op_str = '*'
            elif op.type == TokenType.DIVIDE:
                op_str = '/'
            else:
                op_str = '%'
            right = self.parse_power()
            left = BinaryOp(left, op_str, right, line=op.line, col=op.column)
        return left

    def parse_power(self):
        left = self.parse_unary()
        if self.match(TokenType.POWER):
            op = self.advance()
            right = self.parse_power()  # right-associative
            left = BinaryOp(left, '**', right, line=op.line, col=op.column)
        return left

    def parse_unary(self):
        if self.match(TokenType.MINUS):
            op = self.advance()
            operand = self.parse_unary()
            return UnaryOp('-', operand, line=op.line, col=op.column)
        if self.match(TokenType.NOT):
            op = self.advance()
            operand = self.parse_unary()
            return UnaryOp('not', operand, line=op.line, col=op.column)
        return self.parse_postfix()

    def parse_postfix(self):
        """Parse property access, index access, and function calls."""
        expr = self.parse_primary()

        while True:
            if self.match(TokenType.DOT):
                self.advance()
                prop = self.expect(TokenType.IDENTIFIER, "Expected property name after '.'").value
                expr = PropertyAccess(expr, prop, line=expr.line if hasattr(expr, 'line') else 0, col=0)

                # Check for method call: obj.method(args)
                if self.match(TokenType.LPAREN):
                    args = self.parse_arg_list()
                    expr = FunctionCall(expr, args)

            elif self.match(TokenType.LBRACKET):
                self.advance()
                index = self.parse_expression()
                self.expect(TokenType.RBRACKET, "Expected ']' after index")
                expr = IndexAccess(expr, index)

            elif self.match(TokenType.LPAREN) and isinstance(expr, (Identifier, PropertyAccess, FunctionCall)):
                # Function call: name(args)
                args = self.parse_arg_list()
                expr = FunctionCall(expr, args)

            else:
                break

        return expr

    def parse_arg_list(self):
        """Parse a comma-separated list of arguments in parentheses."""
        self.expect(TokenType.LPAREN, "Expected '('")
        args = []
        while not self.match(TokenType.RPAREN) and not self.at_end():
            args.append(self.parse_expression())
            if self.match(TokenType.COMMA):
                self.advance()
        self.expect(TokenType.RPAREN, "Expected ')' after arguments")
        return args

    def parse_primary(self):
        """Parse a primary expression."""
        token = self.current()

        # Numbers
        if token.type == TokenType.NUMBER:
            self.advance()
            return NumberLiteral(token.value, token.line, token.column)

        # Strings
        if token.type == TokenType.STRING:
            self.advance()
            return StringLiteral(token.value, token.line, token.column)

        # Booleans
        if token.type == TokenType.BOOLEAN:
            self.advance()
            return BooleanLiteral(token.value, token.line, token.column)

        # Nothing/null
        if token.type == TokenType.NOTHING:
            self.advance()
            return NothingLiteral(token.line, token.column)

        # List literals: [1, 2, 3]
        if token.type == TokenType.LBRACKET:
            return self.parse_list_literal()

        # Map literals: {"key": "value"}
        if token.type == TokenType.LBRACE:
            return self.parse_map_literal()

        # Parenthesized expression
        if token.type == TokenType.LPAREN:
            self.advance()
            expr = self.parse_expression()
            self.expect(TokenType.RPAREN, "Expected ')' after expression")
            return expr

        # New expression: new Dog("Rex")
        if token.type == TokenType.NEW:
            self.advance()
            class_name = self.expect(TokenType.IDENTIFIER, "Expected class name after 'new'").value
            args = []
            if self.match(TokenType.LPAREN):
                args = self.parse_arg_list()
            return NewExpression(class_name, args, line=token.line, col=token.column)

        # Self/this reference
        if token.type in (TokenType.THIS, TokenType.SELF):
            self.advance()
            if self.match(TokenType.DOT):
                self.advance()
                prop = self.expect(TokenType.IDENTIFIER, "Expected property name after 'this.'/'self.'").value
                return SelfReference(prop, line=token.line, col=token.column)
            return SelfReference(None, line=token.line, col=token.column)

        # Identifiers
        if token.type == TokenType.IDENTIFIER:
            self.advance()
            return Identifier(token.value, token.line, token.column)

        # 'a'/'an' used as identifier in expression context
        if token.type == TokenType.A:
            self.advance()
            return Identifier(token.value.lower(), token.line, token.column)

        # "makes a new ClassName(args)" — sugar for new
        if token.type == TokenType.MAKES:
            self.advance()
            if self.match(TokenType.A):
                self.advance()
            if self.match(TokenType.NEW):
                self.advance()
            class_name = self.expect(TokenType.IDENTIFIER, "Expected class name").value
            args = []
            if self.match(TokenType.LPAREN):
                args = self.parse_arg_list()
            return NewExpression(class_name, args, line=token.line, col=token.column)

        self.error(f"Unexpected token: {token.type.name} ({token.value!r})")

    def parse_list_literal(self):
        """Parse [1, 2, 3] or a list of: apples, bananas"""
        token = self.advance()  # consume '['
        elements = []
        while not self.match(TokenType.RBRACKET) and not self.at_end():
            elements.append(self.parse_expression())
            if self.match(TokenType.COMMA):
                self.advance()
        self.expect(TokenType.RBRACKET, "Expected ']' after list")
        return ListLiteral(elements, line=token.line, col=token.column)

    def parse_map_literal(self):
        """Parse {"key": "value"}"""
        token = self.advance()  # consume '{'
        entries = []
        while not self.match(TokenType.RBRACE) and not self.at_end():
            key = self.parse_expression()
            self.expect(TokenType.COLON, "Expected ':' after map key")
            value = self.parse_expression()
            entries.append((key, value))
            if self.match(TokenType.COMMA):
                self.advance()
        self.expect(TokenType.RBRACE, "Expected '}' after map")
        return MapLiteral(entries, line=token.line, col=token.column)

    def skip_optional_comma(self):
        """Skip an optional trailing comma."""
        if self.match(TokenType.COMMA):
            self.advance()


def parse(tokens, filename="<stdin>"):
    """Convenience function to parse a token list."""
    parser = Parser(tokens, filename)
    return parser.parse()
