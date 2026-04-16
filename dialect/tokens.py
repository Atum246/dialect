"""
Token types and Token class for the Dialect language.
"""

from enum import Enum, auto
from dataclasses import dataclass
from typing import Any


class TokenType(Enum):
    # Literals
    NUMBER = auto()
    STRING = auto()
    BOOLEAN = auto()
    NOTHING = auto()

    # Identifiers
    IDENTIFIER = auto()

    # Keywords — Declaration
    SET = auto()          # set x to 5
    FIX = auto()          # fix pi to 3.14 (constant)
    IS = auto()           # x is 5 / the name is "John"
    THE = auto()          # the name is "John"
    TO = auto()           # to greet(name) do ... done
    A = auto()            # a number / a text / a Dog
    AS = auto()           # use math as m
    TYPE = auto()         # type keyword for type hints

    # Keywords — Control Flow
    IF = auto()           # if condition, then ...
    THEN = auto()         # optional after if
    OTHERWISE = auto()    # else
    WHILE = auto()        # while condition, do ...
    DO = auto()           # start block
    DONE = auto()         # end block
    FOR = auto()          # for each item in list
    EACH = auto()         # for each
    IN = auto()           # in list / in range
    REPEAT = auto()       # repeat 5 times
    TIMES = auto()        # repeat 5 times
    STOP = auto()         # break
    SKIP = auto()         # continue
    RETURN = auto()       # give back / return
    GIVE = auto()         # give back value

    # Keywords — Logic
    AND = auto()          # and
    OR = auto()           # or
    NOT = auto()          # not
    IS_NOT = auto()       # is not
    IS_A = auto()         # is a
    IS_GREATER = auto()   # is greater than
    IS_LESS = auto()      # is less than
    CONTAINS = auto()     # contains

    # Keywords — Error Handling
    CAREFUL = auto()      # be careful when ...
    WHEN = auto()         # be careful when
    FAILS = auto()        # if something fails
    SOMETHING = auto()    # something
    THROW = auto()        # throw "error message"

    # Keywords — OOP
    CLASS = auto()        # a Dog is defined as: / class Dog
    DEFINED = auto()      # is defined as
    HAS = auto()          # has: name, age
    CAN = auto()          # can: bark, fetch
    THIS = auto()         # this.name
    SELF = auto()         # self.name (alias for this)
    PARENT = auto()       # parent.__init__() / inherit from
    INHERITS = auto()     # a Dog inherits from Animal
    FROM = auto()         # from Animal
    NEW = auto()          # new Dog("Rex")
    MAKES = auto()        # makes a new Dog

    # Keywords — Modules
    USE = auto()          # use "module"
    BRING = auto()        # bring in "module"
    LOAD = auto()         # load "module"
    INTO = auto()         # bring in "json" into json_tools

    # Keywords — I/O
    SAY = auto()          # say "hello"
    ASK = auto()          # ask "What is your name? " for name
    READ = auto()         # read from "file.txt"
    WRITE = auto()        # write "data" to "file.txt"
    APPEND = auto()       # append "data" to "file.txt"
    SHOW = auto()         # show the result (alias for say)

    # Keywords — Iteration helpers
    OF = auto()           # each item of list
    BY = auto()           # increase by 1

    # Operators
    PLUS = auto()         # +
    MINUS = auto()        # -
    MULTIPLY = auto()     # *
    DIVIDE = auto()       # /
    MODULO = auto()       # %
    POWER = auto()        # ^
    ASSIGN = auto()       # = (fallback assignment)

    # Comparison
    EQUALS = auto()       # == / is equal to
    NOT_EQUALS = auto()   # != / is not equal to
    GREATER_THAN = auto() # >
    LESS_THAN = auto()    # <
    GREATER_EQUAL = auto() # >=
    LESS_EQUAL = auto()   # <=
    EQUAL_TO = auto()     # is equal to (text form)

    # Delimiters
    LPAREN = auto()       # (
    RPAREN = auto()       # )
    LBRACKET = auto()     # [
    RBRACKET = auto()     # ]
    LBRACE = auto()       # {
    RBRACE = auto()       # }
    COMMA = auto()        # ,
    DOT = auto()          # .
    COLON = auto()        # :
    SEMICOLON = auto()    # ;
    NEWLINE = auto()      # \n
    ARROW = auto()        # -> (optional sugar)
    FAT_ARROW = auto()    # => (optional sugar)

    # Special
    EOF = auto()
    COMMENT = auto()      # // comment or note: ...
    UNKNOWN = auto()


@dataclass
class Token:
    type: TokenType
    value: Any
    line: int
    column: int
    raw: str = ""

    def __repr__(self):
        return f"Token({self.type.name}, {self.value!r}, L{self.line}:{self.column})"


# Keyword mapping — maps text to token types
KEYWORDS = {
    "set": TokenType.SET,
    "fix": TokenType.FIX,
    "is": TokenType.IS,
    "the": TokenType.THE,
    "to": TokenType.TO,
    "a": TokenType.A,
    "an": TokenType.A,
    "as": TokenType.AS,
    "type": TokenType.TYPE,

    "if": TokenType.IF,
    "then": TokenType.THEN,
    "otherwise": TokenType.OTHERWISE,
    "else": TokenType.OTHERWISE,
    "while": TokenType.WHILE,
    "do": TokenType.DO,
    "done": TokenType.DONE,
    "for": TokenType.FOR,
    "each": TokenType.EACH,
    "every": TokenType.EACH,
    "in": TokenType.IN,
    "repeat": TokenType.REPEAT,
    "times": TokenType.TIMES,
    "stop": TokenType.STOP,
    "skip": TokenType.SKIP,
    "return": TokenType.RETURN,
    "give": TokenType.GIVE,
    "back": TokenType.RETURN,

    "and": TokenType.AND,
    "or": TokenType.OR,
    "not": TokenType.NOT,
    "contains": TokenType.CONTAINS,

    "be": TokenType.CAREFUL,
    "careful": TokenType.WHEN,
    "when": TokenType.WHEN,
    "fails": TokenType.FAILS,
    "something": TokenType.SOMETHING,
    "throw": TokenType.THROW,

    "class": TokenType.CLASS,
    "defined": TokenType.DEFINED,
    "has": TokenType.HAS,
    "can": TokenType.CAN,
    "this": TokenType.THIS,
    "self": TokenType.SELF,
    "parent": TokenType.PARENT,
    "inherits": TokenType.INHERITS,
    "from": TokenType.FROM,
    "new": TokenType.NEW,
    "makes": TokenType.MAKES,

    "use": TokenType.USE,
    "bring": TokenType.BRING,
    "load": TokenType.LOAD,
    "into": TokenType.INTO,

    "say": TokenType.SAY,
    "show": TokenType.SHOW,
    "ask": TokenType.ASK,
    "read": TokenType.READ,
    "write": TokenType.WRITE,
    "append": TokenType.APPEND,

    "of": TokenType.OF,
    "by": TokenType.BY,

    "true": TokenType.BOOLEAN,
    "false": TokenType.BOOLEAN,
    "yes": TokenType.BOOLEAN,
    "no": TokenType.BOOLEAN,
    "nothing": TokenType.NOTHING,
    "none": TokenType.NOTHING,
    "null": TokenType.NOTHING,
    "nil": TokenType.NOTHING,
}

# Compound keyword sequences
COMPOUND_KEYWORDS = [
    (["is", "not"], TokenType.IS_NOT),
    (["is", "a"], TokenType.IS_A),
    (["is", "greater", "than"], TokenType.IS_GREATER),
    (["is", "less", "than"], TokenType.IS_LESS),
    (["is", "equal", "to"], TokenType.EQUAL_TO),
    (["be", "careful", "when"], TokenType.CAREFUL),
    (["if", "something", "fails"], TokenType.FAILS),
    (["give", "back"], TokenType.RETURN),
    (["bring", "in"], TokenType.BRING),
    (["is", "defined", "as"], TokenType.DEFINED),
    (["inherits", "from"], TokenType.INHERITS),
    (["makes", "a", "new"], TokenType.MAKES),
]
