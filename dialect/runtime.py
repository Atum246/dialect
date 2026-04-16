"""
Runtime values and environment (scope) system for Dialect.
"""

import copy


class DialectRuntimeError(Exception):
    """Runtime error with position info."""
    def __init__(self, message, line=0, col=0):
        self.line = line
        self.col = col
        super().__init__(f"Runtime error at line {line}: {message}")


class DialectBreakSignal(Exception):
    """Signal to break out of a loop."""
    pass


class DialectContinueSignal(Exception):
    """Signal to continue to next iteration."""
    pass


class DialectReturnSignal(Exception):
    """Signal to return a value from a function."""
    def __init__(self, value):
        self.value = value


# ─── Value Types ───

class DialectValue:
    """Base class for all Dialect runtime values."""
    pass


class DialectNumber(DialectValue):
    def __init__(self, value):
        self.value = float(value) if isinstance(value, float) or (isinstance(value, str) and '.' in str(value)) else int(value) if isinstance(value, int) else float(value)

    def __repr__(self):
        if isinstance(self.value, float) and self.value == int(self.value):
            return str(int(self.value))
        return str(self.value)

    def is_truthy(self):
        return self.value != 0

    def __eq__(self, other):
        return isinstance(other, DialectNumber) and self.value == other.value

    def __hash__(self):
        return hash(self.value)


class DialectString(DialectValue):
    def __init__(self, value):
        self.value = str(value)

    def __repr__(self):
        return self.value

    def is_truthy(self):
        return len(self.value) > 0

    def __eq__(self, other):
        return isinstance(other, DialectString) and self.value == other.value

    def __hash__(self):
        return hash(self.value)


class DialectBool(DialectValue):
    def __init__(self, value):
        self.value = bool(value)

    def __repr__(self):
        return "true" if self.value else "false"

    def is_truthy(self):
        return self.value

    def __eq__(self, other):
        return isinstance(other, DialectBool) and self.value == other.value

    def __hash__(self):
        return hash(self.value)


class DialectNothing(DialectValue):
    def __init__(self):
        self.value = None

    def __repr__(self):
        return "nothing"

    def is_truthy(self):
        return False

    def __eq__(self, other):
        return isinstance(other, DialectNothing)

    def __hash__(self):
        return hash(None)


class DialectList(DialectValue):
    def __init__(self, elements=None):
        self.value = elements if elements is not None else []

    def __repr__(self):
        items = ', '.join(format_value(e) for e in self.value)
        return f"[{items}]"

    def is_truthy(self):
        return len(self.value) > 0


class DialectMap(DialectValue):
    def __init__(self, entries=None):
        self.value = entries if entries is not None else {}

    def __repr__(self):
        items = ', '.join(f"{format_value(k)}: {format_value(v)}" for k, v in self.value.items())
        return f"{{{items}}}"

    def is_truthy(self):
        return len(self.value) > 0


class DialectFunction(DialectValue):
    def __init__(self, name, params, body, closure, is_native=False, native_fn=None):
        self.name = name
        self.params = params  # list of (name, default_value, type_hint)
        self.body = body
        self.closure = closure
        self.is_native = is_native
        self.native_fn = native_fn

    def __repr__(self):
        return f"<function {self.name}>"

    def is_truthy(self):
        return True


class DialectClass(DialectValue):
    def __init__(self, name, parent_class, properties, methods, constructor):
        self.name = name
        self.parent_class = parent_class
        self.properties = properties
        self.methods = methods
        self.constructor = constructor

    def __repr__(self):
        return f"<class {self.name}>"

    def is_truthy(self):
        return True


class DialectInstance(DialectValue):
    def __init__(self, klass, fields=None):
        self.klass = klass
        self.fields = fields if fields is not None else {}

    def __repr__(self):
        return f"<{self.klass.name} instance>"

    def is_truthy(self):
        return True

    def get(self, name):
        if name in self.fields:
            return self.fields[name]
        # Check methods
        for method in self.klass.methods:
            if method.name == name:
                return DialectFunction(method.name, method.params, method.body, method.closure if hasattr(method, 'closure') else None)
        # Check parent
        if self.klass.parent_class:
            parent_instance = DialectInstance(self.klass.parent_class)
            return parent_instance.get(name)
        return None

    def set(self, name, value):
        self.fields[name] = value


# ─── Environment (Scope) ───

class Environment:
    """Lexical scope for variable bindings."""

    def __init__(self, parent=None):
        self.bindings = {}
        self.parent = parent

    def define(self, name, value):
        """Define a new variable in this scope."""
        self.bindings[name] = value

    def get(self, name, line=0, col=0):
        """Look up a variable by name, walking up the scope chain."""
        if name in self.bindings:
            return self.bindings[name]
        if self.parent:
            return self.parent.get(name, line, col)
        raise DialectRuntimeError(f"I don't know what '{name}' is. Did you define it?", line, col)

    def set(self, name, value, line=0, col=0):
        """Update an existing variable."""
        if name in self.bindings:
            self.bindings[name] = value
            return
        if self.parent:
            self.parent.set(name, value, line, col)
            return
        raise DialectRuntimeError(f"I don't know what '{name}' is. Did you define it?", line, col)

    def has(self, name):
        """Check if a variable exists in this scope chain."""
        if name in self.bindings:
            return True
        if self.parent:
            return self.parent.has(name)
        return False


# ─── Helpers ───

def format_value(value):
    """Format a DialectValue for display."""
    if value is None:
        return "nothing"
    if isinstance(value, DialectNothing):
        return "nothing"
    if isinstance(value, DialectBool):
        return "true" if value.value else "false"
    if isinstance(value, DialectNumber):
        v = value.value
        if isinstance(v, float) and v == int(v):
            return str(int(v))
        return str(v)
    if isinstance(value, DialectString):
        return value.value
    if isinstance(value, DialectList):
        return repr(value)
    if isinstance(value, DialectMap):
        return repr(value)
    if isinstance(value, DialectFunction):
        return repr(value)
    if isinstance(value, DialectClass):
        return repr(value)
    if isinstance(value, DialectInstance):
        return repr(value)
    return str(value)


def to_dialect_value(py_value):
    """Convert a Python value to a Dialect value."""
    if py_value is None:
        return DialectNothing()
    if isinstance(py_value, bool):
        return DialectBool(py_value)
    if isinstance(py_value, (int, float)):
        return DialectNumber(py_value)
    if isinstance(py_value, str):
        return DialectString(py_value)
    if isinstance(py_value, list):
        return DialectList([to_dialect_value(v) for v in py_value])
    if isinstance(py_value, dict):
        return DialectMap({to_dialect_value(k): to_dialect_value(v) for k, v in py_value.items()})
    if isinstance(py_value, DialectValue):
        return py_value
    return DialectString(str(py_value))


def to_python_value(dl_value):
    """Convert a Dialect value to a Python value."""
    if isinstance(dl_value, DialectNothing):
        return None
    if isinstance(dl_value, DialectBool):
        return dl_value.value
    if isinstance(dl_value, DialectNumber):
        return dl_value.value
    if isinstance(dl_value, DialectString):
        return dl_value.value
    if isinstance(dl_value, DialectList):
        return [to_python_value(v) for v in dl_value.value]
    if isinstance(dl_value, DialectMap):
        return {to_python_value(k): to_python_value(v) for k, v in dl_value.value.items()}
    return dl_value


def is_truthy(value):
    """Check if a DialectValue is truthy."""
    if isinstance(value, DialectNothing):
        return False
    if isinstance(value, DialectBool):
        return value.value
    if isinstance(value, DialectNumber):
        return value.value != 0
    if isinstance(value, DialectString):
        return len(value.value) > 0
    if isinstance(value, DialectList):
        return len(value.value) > 0
    if isinstance(value, DialectMap):
        return len(value.value) > 0
    return True
