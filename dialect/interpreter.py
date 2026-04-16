"""
Interpreter for the Dialect programming language.
Walks the AST and executes the program.
"""

import os
import copy
import re

from .ast_nodes import *
from .runtime import (
    Environment, DialectRuntimeError, DialectBreakSignal,
    DialectContinueSignal, DialectReturnSignal,
    DialectValue, DialectNumber, DialectString, DialectBool, DialectNothing,
    DialectList, DialectMap, DialectFunction, DialectClass, DialectInstance,
    to_dialect_value, to_python_value, format_value, is_truthy
)
from .stdlib import register_stdlib
from .lib import register_all_libs


class DialectError(Exception):
    """Formatted error for user-facing output."""
    def __init__(self, message, line=0, col=0, filename="<unknown>"):
        self.message = message
        self.line = line
        self.col = col
        self.filename = filename
        super().__init__(self._format())

    def _format(self):
        location = f"  → File: {self.filename}, Line: {self.line}"
        return f"\n  ⚠️  Dialect Error\n{location}\n  {self.message}\n"


class Interpreter:
    def __init__(self, filename="<stdin>"):
        self.filename = filename
        self.globals = Environment()
        self.env = self.globals
        self.output = []

        # Register standard library
        register_stdlib(self.globals)

        # Register extended libraries (web, database, crypto, regex, etc.)
        register_all_libs(self.globals)

        # Built-in convenience functions
        self._register_builtins()

    def _register_builtins(self):
        """Register additional built-in convenience functions."""
        pass  # Most builtins are in stdlib

    def error(self, message, node=None):
        line = getattr(node, 'line', 0) if node else 0
        col = getattr(node, 'col', 0) if node else 0
        raise DialectError(message, line, col, self.filename)

    # ─── Main Execution ───

    def interpret(self, program):
        """Execute a parsed program."""
        result = None
        for stmt in program.statements:
            result = self.execute(stmt)
        return result

    def execute(self, node):
        """Execute an AST node and return a value."""
        if node is None:
            return DialectNothing()

        if isinstance(node, Program):
            return self.interpret(node)

        if isinstance(node, NumberLiteral):
            return DialectNumber(node.value)

        if isinstance(node, StringLiteral):
            return self._handle_string_interpolation(node)

        if isinstance(node, BooleanLiteral):
            return DialectBool(node.value)

        if isinstance(node, NothingLiteral):
            return DialectNothing()

        if isinstance(node, ListLiteral):
            elements = [self.execute(e) for e in node.elements]
            return DialectList(elements)

        if isinstance(node, MapLiteral):
            entries = {}
            for key_node, val_node in node.entries:
                key = self.execute(key_node)
                val = self.execute(val_node)
                entries[key] = val
            return DialectMap(entries)

        if isinstance(node, Identifier):
            return self.env.get(node.name, node.line, node.col)

        if isinstance(node, VarDeclaration):
            return self._execute_var_declaration(node)

        if isinstance(node, Assignment):
            return self._execute_assignment(node)

        if isinstance(node, BinaryOp):
            return self._execute_binary_op(node)

        if isinstance(node, UnaryOp):
            return self._execute_unary_op(node)

        if isinstance(node, FunctionCall):
            return self._execute_function_call(node)

        if isinstance(node, PropertyAccess):
            return self._execute_property_access(node)

        if isinstance(node, IndexAccess):
            return self._execute_index_access(node)

        if isinstance(node, SelfReference):
            return self._execute_self_reference(node)

        if isinstance(node, NewExpression):
            return self._execute_new_expression(node)

        if isinstance(node, FunctionDef):
            return self._execute_function_def(node)

        if isinstance(node, ClassDef):
            return self._execute_class_def(node)

        if isinstance(node, SayStatement):
            return self._execute_say(node)

        if isinstance(node, AskStatement):
            return self._execute_ask(node)

        if isinstance(node, IfStatement):
            return self._execute_if(node)

        if isinstance(node, WhileStatement):
            return self._execute_while(node)

        if isinstance(node, ForEachStatement):
            return self._execute_for_each(node)

        if isinstance(node, RepeatStatement):
            return self._execute_repeat(node)

        if isinstance(node, ReturnStatement):
            value = self.execute(node.value) if node.value else DialectNothing()
            raise DialectReturnSignal(value)

        if isinstance(node, StopStatement):
            raise DialectBreakSignal()

        if isinstance(node, SkipStatement):
            raise DialectContinueSignal()

        if isinstance(node, TryCatchStatement):
            return self._execute_try_catch(node)

        if isinstance(node, ThrowStatement):
            msg = self.execute(node.expression)
            raise DialectRuntimeError(format_value(msg), node.line, node.col)

        if isinstance(node, ImportStatement):
            return self._execute_import(node)

        if isinstance(node, FileReadStatement):
            return self._execute_file_read(node)

        if isinstance(node, FileWriteStatement):
            return self._execute_file_write(node)

        if isinstance(node, ExpressionStatement):
            return self.execute(node.expression)

        if isinstance(node, LambdaExpr):
            params = [(p, None, None) for p in node.params] if isinstance(node.params[0], str) else node.params
            return DialectFunction("<lambda>", params, node.body, self.env)

        self.error(f"Unknown AST node type: {type(node).__name__}")

    # ─── String Interpolation ───

    def _handle_string_interpolation(self, node):
        """Handle string interpolation like 'Hello, {name}'."""
        text = node.value
        # Find {expression} patterns
        pattern = r'\{([^}]+)\}'
        matches = re.findall(pattern, text)

        if not matches:
            return DialectString(text)

        result = text
        for expr_text in matches:
            # Try to resolve as a simple identifier
            try:
                val = self.env.get(expr_text.strip())
                result = result.replace('{' + expr_text + '}', format_value(val))
            except DialectRuntimeError:
                # Try evaluating the expression
                try:
                    from .lexer import tokenize
                    from .parser import parse as parse_tokens
                    tokens = tokenize(expr_text.strip())
                    ast = parse_tokens(tokens, self.filename)
                    if ast.statements:
                        val = self.execute(ast.statements[0])
                        result = result.replace('{' + expr_text + '}', format_value(val))
                except Exception:
                    pass  # Leave as-is if we can't evaluate

        return DialectString(result)

    # ─── Declarations ───

    def _execute_var_declaration(self, node):
        value = self.execute(node.value) if node.value else DialectNothing()
        self.env.define(node.name, value)
        return value

    def _execute_assignment(self, node):
        value = self.execute(node.value)

        if isinstance(node.target, Identifier):
            self.env.set(node.target.name, value, node.line, node.col)
        elif isinstance(node.target, SelfReference):
            this = self.env.get("this", node.line, node.col)
            if isinstance(this, DialectInstance):
                this.set(node.target.property_name, value)
            else:
                self.error(f"Cannot set property on non-object", node)
        elif isinstance(node.target, PropertyAccess):
            obj = self.execute(node.target.obj)
            if isinstance(obj, DialectInstance):
                obj.set(node.target.property_name, value)
            else:
                self.error(f"Cannot set property on non-object", node)
        elif isinstance(node.target, IndexAccess):
            obj = self.execute(node.target.obj)
            index = self.execute(node.target.index)
            if isinstance(obj, DialectList) and isinstance(index, DialectNumber):
                idx = int(index.value)
                if 0 <= idx < len(obj.value):
                    obj.value[idx] = value
                else:
                    self.error(f"Index {idx} out of bounds", node)
            elif isinstance(obj, DialectMap):
                obj.value[index] = value
            else:
                self.error(f"Cannot index into this value", node)
        else:
            self.error(f"Invalid assignment target", node)

        return value

    # ─── Binary Operations ───

    def _execute_binary_op(self, node):
        left = self.execute(node.left)
        op = node.operator
        right = self.execute(node.right)

        # String concatenation with +
        if op == '+' and (isinstance(left, DialectString) or isinstance(right, DialectString)):
            return DialectString(format_value(left) + format_value(right))

        # List concatenation
        if op == '+' and isinstance(left, DialectList) and isinstance(right, DialectList):
            return DialectList(left.value + right.value)

        # Contains operator
        if op == 'contains':
            if isinstance(right, DialectString) and isinstance(left, DialectString):
                return DialectBool(left.value in right.value)
            if isinstance(right, DialectList):
                return DialectBool(left in right.value)
            if isinstance(right, DialectMap):
                return DialectBool(left in right.value)
            return DialectBool(False)

        # Arithmetic
        if op in ('+', '-', '*', '/', '%', '**'):
            lv = left.value if isinstance(left, DialectNumber) else 0
            rv = right.value if isinstance(right, DialectNumber) else 0

            if op == '+': return DialectNumber(lv + rv)
            if op == '-': return DialectNumber(lv - rv)
            if op == '*': return DialectNumber(lv * rv)
            if op == '/':
                if rv == 0:
                    self.error("Cannot divide by zero", node)
                return DialectNumber(lv / rv)
            if op == '%':
                if rv == 0:
                    self.error("Cannot modulo by zero", node)
                return DialectNumber(lv % rv)
            if op == '**': return DialectNumber(lv ** rv)

        # Comparison
        if op in ('==', '!=', '>', '<', '>=', '<='):
            lv = to_python_value(left)
            rv = to_python_value(right)

            try:
                if op == '==': return DialectBool(lv == rv)
                if op == '!=': return DialectBool(lv != rv)
                if op == '>': return DialectBool(lv > rv)
                if op == '<': return DialectBool(lv < rv)
                if op == '>=': return DialectBool(lv >= rv)
                if op == '<=': return DialectBool(lv <= rv)
            except TypeError:
                return DialectBool(False)

        # Logical
        if op == 'and':
            return DialectBool(is_truthy(left) and is_truthy(right))
        if op == 'or':
            return DialectBool(is_truthy(left) or is_truthy(right))

        self.error(f"Unknown operator: {op}", node)

    # ─── Unary Operations ───

    def _execute_unary_op(self, node):
        operand = self.execute(node.operand)

        if node.operator == '-':
            if isinstance(operand, DialectNumber):
                return DialectNumber(-operand.value)
            self.error("Cannot negate non-number", node)

        if node.operator == 'not':
            return DialectBool(not is_truthy(operand))

        self.error(f"Unknown unary operator: {node.operator}", node)

    # ─── Function Calls ───

    def _execute_function_call(self, node):
        # Get the function
        if isinstance(node.callee, PropertyAccess):
            obj = self.execute(node.callee.obj)
            method_name = node.callee.property_name

            if isinstance(obj, DialectInstance):
                # Look for method
                method = None
                for m in obj.klass.methods:
                    if m.name == method_name:
                        method = m
                        break

                if method:
                    args = [self.execute(a) for a in node.arguments]
                    # Create method environment with 'this'/'self' binding
                    method_env = Environment(method.closure or self.globals)
                    method_env.define("this", obj)
                    method_env.define("self", obj)

                    # Bind parameters
                    for i, (pname, default, _) in enumerate(method.params):
                        if i < len(args):
                            method_env.define(pname, args[i])
                        elif default:
                            method_env.define(pname, self.execute(default))
                        else:
                            method_env.define(pname, DialectNothing())

                    try:
                        self._execute_block(method.body, method_env)
                    except DialectReturnSignal as ret:
                        return ret.value
                    return DialectNothing()

                # Check parent
                if obj.klass.parent_class:
                    parent_instance = DialectInstance(obj.klass.parent_class, obj.fields)
                    for m in obj.klass.parent_class.methods:
                        if m.name == method_name:
                            args = [self.execute(a) for a in node.arguments]
                            method_env = Environment(m.closure or self.globals)
                            method_env.define("this", obj)
                            method_env.define("self", obj)
                            for i, (pname, default, _) in enumerate(m.params):
                                if i < len(args):
                                    method_env.define(pname, args[i])
                                elif default:
                                    method_env.define(pname, self.execute(default))
                                else:
                                    method_env.define(pname, DialectNothing())
                            try:
                                self._execute_block(m.body, method_env)
                            except DialectReturnSignal as ret:
                                return ret.value
                            return DialectNothing()

                self.error(f"'{obj.klass.name}' has no method '{method_name}'", node)

            elif isinstance(obj, DialectMap):
                # Map methods
                args = [self.execute(a) for a in node.arguments]
                if method_name == "get":
                    key = args[0] if args else DialectNothing()
                    return obj.value.get(key, DialectNothing())
                if method_name == "set":
                    if len(args) >= 2:
                        obj.value[args[0]] = args[1]
                    return obj
                if method_name == "has":
                    return DialectBool(args[0] in obj.value if args else False)

            elif isinstance(obj, DialectList):
                # List methods
                args = [self.execute(a) for a in node.arguments]
                if method_name == "push" or method_name == "append":
                    obj.value.extend(args)
                    return obj
                if method_name == "pop":
                    return obj.value.pop() if obj.value else DialectNothing()
                if method_name == "size" or method_name == "length":
                    return DialectNumber(len(obj.value))

            elif isinstance(obj, DialectString):
                # String methods
                args = [self.execute(a) for a in node.arguments]
                if method_name == "length":
                    return DialectNumber(len(obj.value))
                if method_name == "upper":
                    return DialectString(obj.value.upper())
                if method_name == "lower":
                    return DialectString(obj.value.lower())
                if method_name == "trim":
                    return DialectString(obj.value.strip())
                if method_name == "split":
                    sep = args[0].value if args else " "
                    return DialectList([DialectString(p) for p in obj.value.split(sep)])
                if method_name == "replace":
                    if len(args) >= 2:
                        return DialectString(obj.value.replace(args[0].value, args[1].value))
                    return obj
                if method_name == "contains":
                    return DialectBool(args[0].value in obj.value if args else False)
                if method_name == "starts_with":
                    return DialectBool(obj.value.startswith(args[0].value) if args else False)
                if method_name == "ends_with":
                    return DialectBool(obj.value.endswith(args[0].value) if args else False)

            elif isinstance(obj, DialectNumber):
                if method_name == "to_text":
                    return DialectString(format_value(obj))

            self.error(f"Cannot call method '{method_name}' on this type", node)

        # Regular function call
        callee = self.execute(node.callee)

        if not isinstance(callee, DialectFunction):
            self.error(f"'{format_value(callee)}' is not a function", node)

        args = [self.execute(a) for a in node.arguments]

        # Native function
        if callee.is_native:
            return callee.native_fn(args, self.env, self)

        # User-defined function
        call_env = Environment(callee.closure)

        for i, (pname, default, _) in enumerate(callee.params):
            if i < len(args):
                call_env.define(pname, args[i])
            elif default:
                call_env.define(pname, self.execute(default))
            else:
                call_env.define(pname, DialectNothing())

        try:
            self._execute_block(callee.body, call_env)
        except DialectReturnSignal as ret:
            return ret.value

        return DialectNothing()

    # ─── Property & Index Access ───

    def _execute_property_access(self, node):
        obj = self.execute(node.obj)
        prop = node.property_name

        if isinstance(obj, DialectInstance):
            val = obj.get(prop)
            if val is not None:
                return val
            self.error(f"'{obj.klass.name}' has no property '{prop}'", node)

        if isinstance(obj, DialectMap):
            key = DialectString(prop)
            return obj.value.get(key, DialectNothing())

        if isinstance(obj, DialectList):
            if prop == "length":
                return DialectNumber(len(obj.value))
            if prop == "size":
                return DialectNumber(len(obj.value))

        if isinstance(obj, DialectString):
            if prop == "length":
                return DialectNumber(len(obj.value))

        if isinstance(obj, DialectMap):
            if prop == "length" or prop == "size":
                return DialectNumber(len(obj.value))

        self.error(f"Cannot access property '{prop}' on this type", node)

    def _execute_index_access(self, node):
        obj = self.execute(node.obj)
        index = self.execute(node.index)

        if isinstance(obj, DialectList) and isinstance(index, DialectNumber):
            idx = int(index.value)
            if 0 <= idx < len(obj.value):
                return obj.value[idx]
            self.error(f"Index {idx} out of bounds (list has {len(obj.value)} items)", node)

        if isinstance(obj, DialectMap):
            return obj.value.get(index, DialectNothing())

        if isinstance(obj, DialectString) and isinstance(index, DialectNumber):
            idx = int(index.value)
            if 0 <= idx < len(obj.value):
                return DialectString(obj.value[idx])
            self.error(f"Index {idx} out of bounds", node)

        self.error(f"Cannot index into this type", node)

    # ─── Self/This Reference ───

    def _execute_self_reference(self, node):
        this = self.env.get("this", node.line, node.col)
        if node.property_name:
            if isinstance(this, DialectInstance):
                val = this.get(node.property_name)
                if val is not None:
                    return val
            self.error(f"'this' has no property '{node.property_name}'", node)
        return this

    # ─── New Expression ───

    def _execute_new_expression(self, node):
        klass_val = self.env.get(node.class_name, node.line, node.col)

        if not isinstance(klass_val, DialectClass):
            self.error(f"'{node.class_name}' is not a class", node)

        # Create instance
        instance = DialectInstance(klass_val)

        # Initialize properties with defaults
        for prop_name, default_val in klass_val.properties:
            instance.set(prop_name, self.execute(default_val))

        # Call constructor if exists
        if klass_val.constructor:
            args = [self.execute(a) for a in node.arguments]
            constructor_env = Environment(klass_val.constructor.closure or self.globals)
            constructor_env.define("this", instance)
            constructor_env.define("self", instance)

            for i, (pname, default, _) in enumerate(klass_val.constructor.params):
                if i < len(args):
                    constructor_env.define(pname, args[i])
                elif default:
                    constructor_env.define(pname, self.execute(default))
                else:
                    constructor_env.define(pname, DialectNothing())

            try:
                self._execute_block(klass_val.constructor.body, constructor_env)
            except DialectReturnSignal:
                pass

        return instance

    # ─── Function & Class Definitions ───

    def _execute_function_def(self, node):
        fn = DialectFunction(
            name=node.name,
            params=node.params,
            body=node.body,
            closure=self.env
        )
        self.env.define(node.name, fn)
        return fn

    def _execute_class_def(self, node):
        parent_class = None
        if node.parent_class:
            parent_val = self.env.get(node.parent_class, node.line, node.col)
            if isinstance(parent_val, DialectClass):
                parent_class = parent_val
            else:
                self.error(f"'{node.parent_class}' is not a class", node)

        # Set closure for methods
        methods = []
        for m in node.methods:
            fn = DialectFunction(
                name=m.name,
                params=m.params,
                body=m.body,
                closure=self.env
            )
            methods.append(fn)

        constructor = None
        if node.constructor:
            constructor = DialectFunction(
                name=node.constructor.name,
                params=node.constructor.params,
                body=node.constructor.body,
                closure=self.env
            )

        klass = DialectClass(
            name=node.name,
            parent_class=parent_class,
            properties=node.properties,
            methods=methods,
            constructor=constructor
        )
        self.env.define(node.name, klass)
        return klass

    # ─── I/O Statements ───

    def _execute_say(self, node):
        value = self.execute(node.expression)
        output = format_value(value)
        print(output)
        self.output.append(output)
        return DialectNothing()

    def _execute_ask(self, node):
        prompt_val = self.execute(node.prompt)
        prompt = format_value(prompt_val)
        try:
            user_input = input(prompt)
        except EOFError:
            user_input = ""
        self.env.define(node.variable, DialectString(user_input))
        return DialectString(user_input)

    # ─── Control Flow ───

    def _execute_if(self, node):
        condition = self.execute(node.condition)
        if is_truthy(condition):
            return self._execute_block(node.then_body, self.env)
        elif node.else_body:
            return self._execute_block(node.else_body, self.env)
        return DialectNothing()

    def _execute_while(self, node):
        result = DialectNothing()
        while True:
            condition = self.execute(node.condition)
            if not is_truthy(condition):
                break
            try:
                result = self._execute_block(node.body, self.env)
            except DialectBreakSignal:
                break
            except DialectContinueSignal:
                continue
        return result

    def _execute_for_each(self, node):
        iterable = self.execute(node.iterable)
        result = DialectNothing()

        if isinstance(iterable, DialectList):
            items = iterable.value
        elif isinstance(iterable, DialectMap):
            items = list(iterable.value.keys())
        elif isinstance(iterable, DialectString):
            items = [DialectString(c) for c in iterable.value]
        elif isinstance(iterable, DialectNumber):
            items = [DialectNumber(i) for i in range(int(iterable.value))]
        else:
            self.error(f"Cannot iterate over this type", node)
            return result

        for item in items:
            self.env.define(node.variable, item)
            try:
                result = self._execute_block(node.body, self.env)
            except DialectBreakSignal:
                break
            except DialectContinueSignal:
                continue

        return result

    def _execute_repeat(self, node):
        count_val = self.execute(node.count)
        if not isinstance(count_val, DialectNumber):
            self.error("'repeat' requires a number", node)
        count = int(count_val.value)
        result = DialectNothing()

        for i in range(count):
            self.env.define("__index__", DialectNumber(i))
            try:
                result = self._execute_block(node.body, self.env)
            except DialectBreakSignal:
                break
            except DialectContinueSignal:
                continue

        return result

    # ─── Error Handling ───

    def _execute_try_catch(self, node):
        try:
            return self._execute_block(node.try_body, self.env)
        except DialectRuntimeError as e:
            catch_env = Environment(self.env)
            if node.catch_var:
                catch_env.define(node.catch_var, DialectString(str(e)))
            return self._execute_block(node.catch_body, catch_env)

    # ─── Import ───

    def _execute_import(self, node):
        module_name = node.module_name
        alias = node.alias

        # Try to find and load the module
        search_paths = [
            os.path.join(os.getcwd(), f"{module_name}.dl"),
            os.path.join(os.path.dirname(self.filename), f"{module_name}.dl") if self.filename != "<stdin>" else None,
            os.path.join(os.getcwd(), module_name, "init.dl"),
        ]
        search_paths = [p for p in search_paths if p]

        module_file = None
        for path in search_paths:
            if os.path.exists(path):
                module_file = path
                break

        if not module_file:
            # Check if it's a built-in module
            return DialectNothing()

        # Execute the module in its own environment
        with open(module_file, 'r', encoding='utf-8') as f:
            source = f.read()

        from .lexer import tokenize
        from .parser import parse as parse_tokens

        tokens = tokenize(source, module_file)
        ast = parse_tokens(tokens, module_file)

        module_env = Environment(self.globals)
        module_interpreter = Interpreter(module_file)
        module_interpreter.env = module_env
        module_interpreter.globals = module_env
        register_stdlib(module_env)

        module_interpreter.interpret(ast)

        # Bind the module
        module_map = DialectMap()
        for name, value in module_env.bindings.items():
            module_map.value[DialectString(name)] = value

        name = alias or module_name
        self.env.define(name, module_map)
        return module_map

    # ─── File I/O ───

    def _execute_file_read(self, node):
        path_val = self.execute(node.path)
        path = format_value(path_val)
        try:
            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()
            value = DialectString(content)
            if node.variable:
                self.env.define(node.variable, value)
            return value
        except FileNotFoundError:
            self.error(f"File not found: {path}", node)
        except Exception as e:
            self.error(f"Error reading file: {e}", node)

    def _execute_file_write(self, node):
        data_val = self.execute(node.data)
        path_val = self.execute(node.path)
        data = format_value(data_val)
        path = format_value(path_val)
        try:
            mode = 'a' if node.append else 'w'
            with open(path, mode, encoding='utf-8') as f:
                f.write(data)
            return DialectBool(True)
        except Exception as e:
            self.error(f"Error writing file: {e}", node)

    # ─── Block Execution ───

    def _execute_block(self, statements, env):
        """Execute a block of statements in a given environment."""
        previous_env = self.env
        self.env = env
        result = DialectNothing()
        try:
            for stmt in statements:
                result = self.execute(stmt)
        finally:
            self.env = previous_env
        return result

    # ─── Function Body Execution (for stdlib higher-order functions) ───

    def execute_function_body(self, fn, env, args=None):
        """Execute a function body in the given environment."""
        previous_env = self.env
        self.env = env
        try:
            self._execute_block(fn.body, env)
        except DialectReturnSignal as ret:
            return ret.value
        finally:
            self.env = previous_env
        return DialectNothing()


def run(source, filename="<stdin>"):
    """Run Dialect source code and return the result."""
    from .lexer import tokenize
    from .parser import parse as parse_tokens

    try:
        tokens = tokenize(source, filename)
        ast = parse_tokens(tokens, filename)
        interpreter = Interpreter(filename)
        result = interpreter.interpret(ast)
        return result
    except DialectError:
        raise
    except Exception as e:
        raise DialectError(str(e), filename=filename)
