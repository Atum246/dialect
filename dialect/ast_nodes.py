"""
Abstract Syntax Tree node definitions for the Dialect language.
"""


class ASTNode:
    """Base class for all AST nodes."""
    pass


class Program(ASTNode):
    """Root node — a list of statements."""
    def __init__(self, statements):
        self.statements = statements


# ─── Literals ───

class NumberLiteral(ASTNode):
    def __init__(self, value, line, col):
        self.value = value
        self.line = line
        self.col = col


class StringLiteral(ASTNode):
    def __init__(self, value, line, col):
        self.value = value
        self.line = line
        self.col = col


class BooleanLiteral(ASTNode):
    def __init__(self, value, line, col):
        self.value = value
        self.line = line
        self.col = col


class NothingLiteral(ASTNode):
    def __init__(self, line, col):
        self.line = line
        self.col = col


class ListLiteral(ASTNode):
    def __init__(self, elements, line, col):
        self.elements = elements
        self.line = line
        self.col = col


class MapLiteral(ASTNode):
    def __init__(self, entries, line, col):
        self.entries = entries  # list of (key, value) tuples
        self.line = line
        self.col = col


# ─── Variables ───

class Identifier(ASTNode):
    def __init__(self, name, line, col):
        self.name = name
        self.line = line
        self.col = col


class VarDeclaration(ASTNode):
    """set x to 5 / the name is "John" / fix pi to 3.14"""
    def __init__(self, name, value, is_constant=False, type_hint=None, line=0, col=0):
        self.name = name
        self.value = value
        self.is_constant = is_constant
        self.type_hint = type_hint
        self.line = line
        self.col = col


class Assignment(ASTNode):
    """x = 5 / x is now 5"""
    def __init__(self, target, value, line=0, col=0):
        self.target = target
        self.value = value
        self.line = line
        self.col = col


# ─── Expressions ───

class BinaryOp(ASTNode):
    def __init__(self, left, operator, right, line=0, col=0):
        self.left = left
        self.operator = operator
        self.right = right
        self.line = line
        self.col = col


class UnaryOp(ASTNode):
    def __init__(self, operator, operand, line=0, col=0):
        self.operator = operator
        self.operand = operand
        self.line = line
        self.col = col


class FunctionCall(ASTNode):
    def __init__(self, callee, arguments, line=0, col=0):
        self.callee = callee
        self.arguments = arguments
        self.line = line
        self.col = col


class PropertyAccess(ASTNode):
    """obj.property"""
    def __init__(self, obj, property_name, line=0, col=0):
        self.obj = obj
        self.property_name = property_name
        self.line = line
        self.col = col


class IndexAccess(ASTNode):
    """list[0] / map["key"]"""
    def __init__(self, obj, index, line=0, col=0):
        self.obj = obj
        self.index = index
        self.line = line
        self.col = col


class StringInterpolation(ASTNode):
    """'Hello, {name}'"""
    def __init__(self, parts, line=0, col=0):
        self.parts = parts  # list of string literals and expression nodes
        self.line = line
        self.col = col


class LambdaExpr(ASTNode):
    """(x, y) => x + y"""
    def __init__(self, params, body, line=0, col=0):
        self.params = params
        self.body = body
        self.line = line
        self.col = col


# ─── Statements ───

class ExpressionStatement(ASTNode):
    """An expression used as a statement."""
    def __init__(self, expression, line=0, col=0):
        self.expression = expression
        self.line = line
        self.col = col


class SayStatement(ASTNode):
    """say "hello" / show the result"""
    def __init__(self, expression, line=0, col=0):
        self.expression = expression
        self.line = line
        self.col = col


class AskStatement(ASTNode):
    """ask "What is your name? " for name"""
    def __init__(self, prompt, variable, line=0, col=0):
        self.prompt = prompt
        self.variable = variable
        self.line = line
        self.col = col


class ReturnStatement(ASTNode):
    """give back x / return x"""
    def __init__(self, value=None, line=0, col=0):
        self.value = value
        self.line = line
        self.col = col


class StopStatement(ASTNode):
    """stop (break)"""
    def __init__(self, line=0, col=0):
        self.line = line
        self.col = col


class SkipStatement(ASTNode):
    """skip (continue)"""
    def __init__(self, line=0, col=0):
        self.line = line
        self.col = col


# ─── Control Flow ───

class IfStatement(ASTNode):
    """if condition, then ... otherwise ..."""
    def __init__(self, condition, then_body, else_body=None, line=0, col=0):
        self.condition = condition
        self.then_body = then_body
        self.else_body = else_body
        self.line = line
        self.col = col


class WhileStatement(ASTNode):
    """while condition, do ... done"""
    def __init__(self, condition, body, line=0, col=0):
        self.condition = condition
        self.body = body
        self.line = line
        self.col = col


class ForEachStatement(ASTNode):
    """for each item in list, do ... done"""
    def __init__(self, variable, iterable, body, line=0, col=0):
        self.variable = variable
        self.iterable = iterable
        self.body = body
        self.line = line
        self.col = col


class RepeatStatement(ASTNode):
    """repeat 5 times, do ... done"""
    def __init__(self, count, body, line=0, col=0):
        self.count = count
        self.body = body
        self.line = line
        self.col = col


class CheckStatement(ASTNode):
    """check value: if "red", ... otherwise ..."""
    def __init__(self, subject, cases, default=None, line=0, col=0):
        self.subject = subject
        self.cases = cases  # list of (value, body) tuples
        self.default = default
        self.line = line
        self.col = col


# ─── Error Handling ───

class TryCatchStatement(ASTNode):
    """be careful when ... if something fails ..."""
    def __init__(self, try_body, catch_var, catch_body, line=0, col=0):
        self.try_body = try_body
        self.catch_var = catch_var
        self.catch_body = catch_body
        self.line = line
        self.col = col


class ThrowStatement(ASTNode):
    """throw "error message" """
    def __init__(self, expression, line=0, col=0):
        self.expression = expression
        self.line = line
        self.col = col


# ─── Functions ───

class FunctionDef(ASTNode):
    """to greet(name) do ... done"""
    def __init__(self, name, params, body, line=0, col=0):
        self.name = name
        self.params = params  # list of (name, default_value, type_hint) tuples
        self.body = body
        self.line = line
        self.col = col


# ─── OOP ───

class ClassDef(ASTNode):
    """a Dog is defined as: / class Dog ... done"""
    def __init__(self, name, parent_class, properties, methods, constructor, line=0, col=0):
        self.name = name
        self.parent_class = parent_class
        self.properties = properties  # list of (name, default_value) tuples
        self.methods = methods        # list of FunctionDef
        self.constructor = constructor  # FunctionDef or None
        self.line = line
        self.col = col


class NewExpression(ASTNode):
    """new Dog("Rex") / makes a new Dog with "Rex" """
    def __init__(self, class_name, arguments, line=0, col=0):
        self.class_name = class_name
        self.arguments = arguments
        self.line = line
        self.col = col


class SelfReference(ASTNode):
    """this.x / self.x"""
    def __init__(self, property_name=None, line=0, col=0):
        self.property_name = property_name
        self.line = line
        self.col = col


# ─── Modules ───

class ImportStatement(ASTNode):
    """use "math" / bring in "json" / load "web" """
    def __init__(self, module_name, alias=None, line=0, col=0):
        self.module_name = module_name
        self.alias = alias
        self.line = line
        self.col = col


# ─── File I/O ───

class FileReadStatement(ASTNode):
    """read from "file.txt" / read from "file.txt" into content"""
    def __init__(self, path, variable=None, line=0, col=0):
        self.path = path
        self.variable = variable
        self.line = line
        self.col = col


class FileWriteStatement(ASTNode):
    """write "data" to "file.txt" / append "data" to "file.txt" """
    def __init__(self, data, path, append=False, line=0, col=0):
        self.data = data
        self.path = path
        self.append = append
        self.line = line
        self.col = col
