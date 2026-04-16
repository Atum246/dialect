"""
Standard library for the Dialect programming language.
Provides built-in functions for text, lists, math, files, HTTP, JSON, and system operations.
"""

import math
import random
import time
import os
import sys
import json
import re
import subprocess
import platform

from ..runtime import (
    DialectValue, DialectNumber, DialectString, DialectBool, DialectNothing,
    DialectList, DialectMap, DialectFunction, DialectRuntimeError,
    to_dialect_value, to_python_value, format_value, is_truthy
)


def native_function(name, params=None):
    """Decorator to create a native function."""
    def decorator(fn):
        fn._dialect_name = name
        fn._dialect_params = params or []
        fn._dialect_is_native = True
        return fn
    return decorator


# ─── Text (String) Functions ───

@native_function("length", ["text"])
def std_length(args, env, interp):
    val = args[0]
    if isinstance(val, DialectString):
        return DialectNumber(len(val.value))
    if isinstance(val, DialectList):
        return DialectNumber(len(val.value))
    if isinstance(val, DialectMap):
        return DialectNumber(len(val.value))
    return DialectNumber(len(str(val)))


@native_function("upper", ["text"])
def std_upper(args, env, interp):
    return DialectString(args[0].value.upper())


@native_function("lower", ["text"])
def std_lower(args, env, interp):
    return DialectString(args[0].value.lower())


@native_function("trim", ["text"])
def std_trim(args, env, interp):
    return DialectString(args[0].value.strip())


@native_function("split", ["text", "separator"])
def std_split(args, env, interp):
    text = args[0].value
    sep = args[1].value if len(args) > 1 else " "
    parts = text.split(sep)
    return DialectList([DialectString(p) for p in parts])


@native_function("join", ["list", "separator"])
def std_join(args, env, interp):
    lst = args[0].value
    sep = args[1].value if len(args) > 1 else ", "
    parts = [format_value(v) for v in lst]
    return DialectString(sep.join(parts))


@native_function("replace", ["text", "old", "new"])
def std_replace(args, env, interp):
    text = args[0].value
    old = args[1].value
    new = args[2].value
    return DialectString(text.replace(old, new))


@native_function("find", ["text", "search"])
def std_find(args, env, interp):
    text = args[0].value
    search = args[1].value
    idx = text.find(search)
    return DialectNumber(idx if idx >= 0 else -1)


@native_function("contains_text", ["text", "search"])
def std_contains_text(args, env, interp):
    text = args[0].value
    search = args[1].value
    return DialectBool(search in text)


@native_function("starts_with", ["text", "prefix"])
def std_starts_with(args, env, interp):
    return DialectBool(args[0].value.startswith(args[1].value))


@native_function("ends_with", ["text", "suffix"])
def std_ends_with(args, env, interp):
    return DialectBool(args[0].value.endswith(args[1].value))


@native_function("repeat_text", ["text", "count"])
def std_repeat_text(args, env, interp):
    return DialectString(args[0].value * int(args[1].value))


@native_function("slice_text", ["text", "start", "end"])
def std_slice_text(args, env, interp):
    text = args[0].value
    start = int(args[1].value)
    end = int(args[2].value) if len(args) > 2 else None
    return DialectString(text[start:end])


@native_function("char_at", ["text", "index"])
def std_char_at(args, env, interp):
    text = args[0].value
    idx = int(args[1].value)
    if 0 <= idx < len(text):
        return DialectString(text[idx])
    return DialectNothing()


@native_function("to_number", ["text"])
def std_to_number(args, env, interp):
    try:
        v = args[0].value
        if '.' in v:
            return DialectNumber(float(v))
        return DialectNumber(int(v))
    except (ValueError, TypeError):
        raise DialectRuntimeError(f"Cannot convert '{args[0].value}' to a number")


@native_function("to_text", ["value"])
def std_to_text(args, env, interp):
    return DialectString(format_value(args[0]))


@native_function("format", ["template"])
def std_format(args, env, interp):
    """Simple string formatting: format("Hello {0} {1}", "John", "Doe")"""
    template = args[0].value
    for i, arg in enumerate(args[1:]):
        template = template.replace(f"{{{i}}}", format_value(arg))
    return DialectString(template)


# ─── List Functions ───

@native_function("add", ["list", "item"])
def std_add(args, env, interp):
    lst = args[0]
    if isinstance(lst, DialectList):
        lst.value.append(args[1])
        return lst
    raise DialectRuntimeError("'add' expects a list")


@native_function("remove_item", ["list", "index"])
def std_remove_item(args, env, interp):
    lst = args[0]
    idx = int(args[1].value)
    if isinstance(lst, DialectList) and 0 <= idx < len(lst.value):
        removed = lst.value.pop(idx)
        return removed
    raise DialectRuntimeError("Index out of bounds for 'remove'")


@native_function("insert", ["list", "index", "item"])
def std_insert(args, env, interp):
    lst = args[0]
    idx = int(args[1].value)
    if isinstance(lst, DialectList):
        lst.value.insert(idx, args[2])
        return lst
    raise DialectRuntimeError("'insert' expects a list")


@native_function("sort_list", ["list"])
def std_sort_list(args, env, interp):
    lst = args[0]
    if isinstance(lst, DialectList):
        sorted_vals = sorted(lst.value, key=lambda v: to_python_value(v) or 0)
        return DialectList(sorted_vals)
    raise DialectRuntimeError("'sort' expects a list")


@native_function("reverse_list", ["list"])
def std_reverse_list(args, env, interp):
    lst = args[0]
    if isinstance(lst, DialectList):
        return DialectList(list(reversed(lst.value)))
    raise DialectRuntimeError("'reverse' expects a list")


@native_function("map_list", ["list", "function"])
def std_map_list(args, env, interp):
    lst = args[0]
    fn = args[1]
    if isinstance(lst, DialectList) and isinstance(fn, DialectFunction):
        result = []
        for item in lst.value:
            call_env = Environment(fn.closure)
            if fn.params:
                call_env.define(fn.params[0][0], item)
            result.append(interp.execute_function_body(fn, call_env, [item]))
        return DialectList(result)
    raise DialectRuntimeError("'map' expects a list and a function")


@native_function("filter_list", ["list", "function"])
def std_filter_list(args, env, interp):
    lst = args[0]
    fn = args[1]
    if isinstance(lst, DialectList) and isinstance(fn, DialectFunction):
        result = []
        for item in lst.value:
            call_env = Environment(fn.closure)
            if fn.params:
                call_env.define(fn.params[0][0], item)
            cond = interp.execute_function_body(fn, call_env, [item])
            if is_truthy(cond):
                result.append(item)
        return DialectList(result)
    raise DialectRuntimeError("'filter' expects a list and a function")


@native_function("find_in_list", ["list", "function"])
def std_find_in_list(args, env, interp):
    lst = args[0]
    fn = args[1]
    if isinstance(lst, DialectList) and isinstance(fn, DialectFunction):
        for item in lst.value:
            call_env = Environment(fn.closure)
            if fn.params:
                call_env.define(fn.params[0][0], item)
            cond = interp.execute_function_body(fn, call_env, [item])
            if is_truthy(cond):
                return item
        return DialectNothing()
    raise DialectRuntimeError("'find' expects a list and a function")


@native_function("contains_item", ["list", "item"])
def std_contains_item(args, env, interp):
    lst = args[0]
    item = args[1]
    if isinstance(lst, DialectList):
        return DialectBool(item in lst.value)
    return DialectBool(False)


@native_function("first", ["list"])
def std_first(args, env, interp):
    lst = args[0]
    if isinstance(lst, DialectList) and lst.value:
        return lst.value[0]
    return DialectNothing()


@native_function("last", ["list"])
def std_last(args, env, interp):
    lst = args[0]
    if isinstance(lst, DialectList) and lst.value:
        return lst.value[-1]
    return DialectNothing()


@native_function("slice_list", ["list", "start", "end"])
def std_slice_list(args, env, interp):
    lst = args[0]
    start = int(args[1].value)
    end = int(args[2].value) if len(args) > 2 else None
    if isinstance(lst, DialectList):
        return DialectList(lst.value[start:end])
    raise DialectRuntimeError("'slice' expects a list")


@native_function("flatten", ["list"])
def std_flatten(args, env, interp):
    lst = args[0]
    if isinstance(lst, DialectList):
        result = []
        for item in lst.value:
            if isinstance(item, DialectList):
                result.extend(item.value)
            else:
                result.append(item)
        return DialectList(result)
    raise DialectRuntimeError("'flatten' expects a list")


# ─── Map Functions ───

@native_function("keys", ["map"])
def std_keys(args, env, interp):
    m = args[0]
    if isinstance(m, DialectMap):
        return DialectList(list(m.value.keys()))
    raise DialectRuntimeError("'keys' expects a map")


@native_function("values", ["map"])
def std_values(args, env, interp):
    m = args[0]
    if isinstance(m, DialectMap):
        return DialectList(list(m.value.values()))
    raise DialectRuntimeError("'values' expects a map")


@native_function("has_key", ["map", "key"])
def std_has_key(args, env, interp):
    m = args[0]
    key = args[1]
    if isinstance(m, DialectMap):
        return DialectBool(key in m.value)
    return DialectBool(False)


@native_function("merge_maps", ["map1", "map2"])
def std_merge_maps(args, env, interp):
    m1 = args[0]
    m2 = args[1]
    if isinstance(m1, DialectMap) and isinstance(m2, DialectMap):
        result = dict(m1.value)
        result.update(m2.value)
        return DialectMap(result)
    raise DialectRuntimeError("'merge' expects two maps")


# ─── Math Functions ───

@native_function("absolute", ["number"])
def std_absolute(args, env, interp):
    return DialectNumber(abs(args[0].value))


@native_function("round_number", ["number", "decimals"])
def std_round_number(args, env, interp):
    n = args[0].value
    d = int(args[1].value) if len(args) > 1 else 0
    return DialectNumber(round(n, d))


@native_function("ceiling", ["number"])
def std_ceiling(args, env, interp):
    return DialectNumber(math.ceil(args[0].value))


@native_function("floor_number", ["number"])
def std_floor_number(args, env, interp):
    return DialectNumber(math.floor(args[0].value))


@native_function("sqrt_number", ["number"])
def std_sqrt_number(args, env, interp):
    n = args[0].value
    if n < 0:
        raise DialectRuntimeError("Cannot take square root of a negative number")
    return DialectNumber(math.sqrt(n))


@native_function("power_number", ["base", "exponent"])
def std_power_number(args, env, interp):
    return DialectNumber(args[0].value ** args[1].value)


@native_function("max_number", ["a", "b"])
def std_max_number(args, env, interp):
    return DialectNumber(max(args[0].value, args[1].value))


@native_function("min_number", ["a", "b"])
def std_min_number(args, env, interp):
    return DialectNumber(min(args[0].value, args[1].value))


@native_function("clamp", ["value", "min_val", "max_val"])
def std_clamp(args, env, interp):
    return DialectNumber(max(args[1].value, min(args[2].value, args[0].value)))


@native_function("random_number", ["min_val", "max_val"])
def std_random_number(args, env, interp):
    a = args[0].value if len(args) > 0 else 0
    b = args[1].value if len(args) > 1 else 1
    if isinstance(a, int) and isinstance(b, int) or a == int(a) and b == int(b):
        return DialectNumber(random.randint(int(a), int(b)))
    return DialectNumber(random.uniform(a, b))


@native_function("sin_number", ["angle"])
def std_sin_number(args, env, interp):
    return DialectNumber(math.sin(args[0].value))


@native_function("cos_number", ["angle"])
def std_cos_number(args, env, interp):
    return DialectNumber(math.cos(args[0].value))


@native_function("tan_number", ["angle"])
def std_tan_number(args, env, interp):
    return DialectNumber(math.tan(args[0].value))


@native_function("log_number", ["number", "base"])
def std_log_number(args, env, interp):
    n = args[0].value
    b = args[1].value if len(args) > 1 else math.e
    return DialectNumber(math.log(n, b))


# ─── Type Functions ───

@native_function("type_of", ["value"])
def std_type_of(args, env, interp):
    v = args[0]
    if isinstance(v, DialectNothing):
        return DialectString("nothing")
    if isinstance(v, DialectBool):
        return DialectString("boolean")
    if isinstance(v, DialectNumber):
        return DialectString("number")
    if isinstance(v, DialectString):
        return DialectString("text")
    if isinstance(v, DialectList):
        return DialectString("list")
    if isinstance(v, DialectMap):
        return DialectString("map")
    if isinstance(v, DialectFunction):
        return DialectString("function")
    if isinstance(v, DialectClass):
        return DialectString("class")
    return DialectString("unknown")


@native_function("is_number", ["value"])
def std_is_number(args, env, interp):
    return DialectBool(isinstance(args[0], DialectNumber))


@native_function("is_text", ["value"])
def std_is_text(args, env, interp):
    return DialectBool(isinstance(args[0], DialectString))


@native_function("is_list", ["value"])
def std_is_list(args, env, interp):
    return DialectBool(isinstance(args[0], DialectList))


@native_function("is_map", ["value"])
def std_is_map(args, env, interp):
    return DialectBool(isinstance(args[0], DialectMap))


@native_function("is_boolean", ["value"])
def std_is_boolean(args, env, interp):
    return DialectBool(isinstance(args[0], DialectBool))


@native_function("is_nothing", ["value"])
def std_is_nothing(args, env, interp):
    return DialectBool(isinstance(args[0], DialectNothing))


# ─── File System ───

@native_function("read_file", ["path"])
def std_read_file(args, env, interp):
    path = args[0].value
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return DialectString(f.read())
    except FileNotFoundError:
        raise DialectRuntimeError(f"File not found: {path}")
    except Exception as e:
        raise DialectRuntimeError(f"Error reading file: {e}")


@native_function("write_file", ["path", "content"])
def std_write_file(args, env, interp):
    path = args[0].value
    content = format_value(args[1])
    try:
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
        return DialectBool(True)
    except Exception as e:
        raise DialectRuntimeError(f"Error writing file: {e}")


@native_function("append_file", ["path", "content"])
def std_append_file(args, env, interp):
    path = args[0].value
    content = format_value(args[1])
    try:
        with open(path, 'a', encoding='utf-8') as f:
            f.write(content)
        return DialectBool(True)
    except Exception as e:
        raise DialectRuntimeError(f"Error appending to file: {e}")


@native_function("file_exists", ["path"])
def std_file_exists(args, env, interp):
    return DialectBool(os.path.exists(args[0].value))


@native_function("list_files", ["path"])
def std_list_files(args, env, interp):
    path = args[0].value if len(args) > 0 and not isinstance(args[0], DialectNothing) else "."
    try:
        files = os.listdir(path)
        return DialectList([DialectString(f) for f in files])
    except Exception as e:
        raise DialectRuntimeError(f"Error listing files: {e}")


@native_function("is_directory", ["path"])
def std_is_directory(args, env, interp):
    return DialectBool(os.path.isdir(args[0].value))


@native_function("create_directory", ["path"])
def std_create_directory(args, env, interp):
    try:
        os.makedirs(args[0].value, exist_ok=True)
        return DialectBool(True)
    except Exception as e:
        raise DialectRuntimeError(f"Error creating directory: {e}")


@native_function("delete_file", ["path"])
def std_delete_file(args, env, interp):
    path = args[0].value
    try:
        if os.path.isfile(path):
            os.remove(path)
        elif os.path.isdir(path):
            os.rmdir(path)
        return DialectBool(True)
    except Exception as e:
        raise DialectRuntimeError(f"Error deleting: {e}")


# ─── HTTP Functions ───

@native_function("http_get", ["url", "headers"])
def std_http_get(args, env, interp):
    url = args[0].value
    headers = {}
    if len(args) > 1 and isinstance(args[1], DialectMap):
        for k, v in args[1].value.items():
            headers[format_value(k)] = format_value(v)
    try:
        import urllib.request
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=30) as response:
            body = response.read().decode('utf-8')
            status = response.status
            resp_headers = dict(response.headers)
            return DialectMap({
                DialectString("status"): DialectNumber(status),
                DialectString("body"): DialectString(body),
                DialectString("headers"): DialectMap({
                    DialectString(k): DialectString(v) for k, v in resp_headers.items()
                })
            })
    except Exception as e:
        raise DialectRuntimeError(f"HTTP GET error: {e}")


@native_function("http_post", ["url", "body", "headers"])
def std_http_post(args, env, interp):
    url = args[0].value
    body = format_value(args[1]) if len(args) > 1 else ""
    headers = {"Content-Type": "application/json"}
    if len(args) > 2 and isinstance(args[2], DialectMap):
        for k, v in args[2].value.items():
            headers[format_value(k)] = format_value(v)
    try:
        import urllib.request
        data = body.encode('utf-8')
        req = urllib.request.Request(url, data=data, headers=headers, method='POST')
        with urllib.request.urlopen(req, timeout=30) as response:
            resp_body = response.read().decode('utf-8')
            status = response.status
            return DialectMap({
                DialectString("status"): DialectNumber(status),
                DialectString("body"): DialectString(resp_body),
            })
    except Exception as e:
        raise DialectRuntimeError(f"HTTP POST error: {e}")


@native_function("http_put", ["url", "body", "headers"])
def std_http_put(args, env, interp):
    url = args[0].value
    body = format_value(args[1]) if len(args) > 1 else ""
    headers = {"Content-Type": "application/json"}
    if len(args) > 2 and isinstance(args[2], DialectMap):
        for k, v in args[2].value.items():
            headers[format_value(k)] = format_value(v)
    try:
        import urllib.request
        data = body.encode('utf-8')
        req = urllib.request.Request(url, data=data, headers=headers, method='PUT')
        with urllib.request.urlopen(req, timeout=30) as response:
            resp_body = response.read().decode('utf-8')
            status = response.status
            return DialectMap({
                DialectString("status"): DialectNumber(status),
                DialectString("body"): DialectString(resp_body),
            })
    except Exception as e:
        raise DialectRuntimeError(f"HTTP PUT error: {e}")


@native_function("http_delete", ["url", "headers"])
def std_http_delete(args, env, interp):
    url = args[0].value
    headers = {}
    if len(args) > 1 and isinstance(args[1], DialectMap):
        for k, v in args[1].value.items():
            headers[format_value(k)] = format_value(v)
    try:
        import urllib.request
        req = urllib.request.Request(url, headers=headers, method='DELETE')
        with urllib.request.urlopen(req, timeout=30) as response:
            body = response.read().decode('utf-8')
            status = response.status
            return DialectMap({
                DialectString("status"): DialectNumber(status),
                DialectString("body"): DialectString(body),
            })
    except Exception as e:
        raise DialectRuntimeError(f"HTTP DELETE error: {e}")


# ─── JSON Functions ───

@native_function("json_parse", ["text"])
def std_json_parse(args, env, interp):
    text = args[0].value
    try:
        data = json.loads(text)
        return to_dialect_value(data)
    except json.JSONDecodeError as e:
        raise DialectRuntimeError(f"JSON parse error: {e}")


@native_function("json_stringify", ["value"])
def std_json_stringify(args, env, interp):
    py_val = to_python_value(args[0])
    try:
        return DialectString(json.dumps(py_val, indent=2, ensure_ascii=False))
    except Exception as e:
        raise DialectRuntimeError(f"JSON stringify error: {e}")


# ─── System Functions ───

@native_function("current_time", [])
def std_current_time(args, env, interp):
    return DialectNumber(time.time())


@native_function("sleep_seconds", ["seconds"])
def std_sleep_seconds(args, env, interp):
    time.sleep(args[0].value)
    return DialectNothing()


@native_function("run_command", ["command"])
def std_run_command(args, env, interp):
    cmd = args[0].value
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=60)
        return DialectMap({
            DialectString("output"): DialectString(result.stdout),
            DialectString("error"): DialectString(result.stderr),
            DialectString("code"): DialectNumber(result.returncode),
        })
    except subprocess.TimeoutExpired:
        raise DialectRuntimeError("Command timed out after 60 seconds")
    except Exception as e:
        raise DialectRuntimeError(f"Command error: {e}")


@native_function("get_environment", ["name"])
def std_get_environment(args, env, interp):
    val = os.environ.get(args[0].value)
    return DialectString(val) if val else DialectNothing()


@native_function("system_info", [])
def std_system_info(args, env, interp):
    return DialectMap({
        DialectString("platform"): DialectString(platform.system()),
        DialectString("version"): DialectString(platform.version()),
        DialectString("machine"): DialectString(platform.machine()),
        DialectString("python"): DialectString(platform.python_version()),
    })


@native_function("exit_program", ["code"])
def std_exit_program(args, env, interp):
    code = int(args[0].value) if args else 0
    sys.exit(code)


@native_function("args_list", [])
def std_args_list(args, env, interp):
    return DialectList([DialectString(a) for a in sys.argv])


@native_function("print_value", ["value"])
def std_print_value(args, env, interp):
    print(format_value(args[0]), end='')
    return DialectNothing()


@native_function("input_text", ["prompt"])
def std_input_text(args, env, interp):
    prompt = args[0].value if args else ""
    val = input(prompt)
    return DialectString(val)


@native_function("range_list", ["start", "end", "step"])
def std_range_list(args, env, interp):
    start = int(args[0].value)
    end = int(args[1].value)
    step = int(args[2].value) if len(args) > 2 and args[2] else 1
    items = list(range(start, end, step))
    return DialectList([DialectNumber(i) for i in items])


@native_function("enumerate_list", ["list"])
def std_enumerate_list(args, env, interp):
    lst = args[0]
    if isinstance(lst, DialectList):
        result = []
        for i, item in enumerate(lst.value):
            result.append(DialectList([DialectNumber(i), item]))
        return DialectList(result)
    raise DialectRuntimeError("'enumerate' expects a list")


@native_function("zip_lists", ["list1", "list2"])
def std_zip_lists(args, env, interp):
    l1 = args[0]
    l2 = args[1]
    if isinstance(l1, DialectList) and isinstance(l2, DialectList):
        result = []
        for a, b in zip(l1.value, l2.value):
            result.append(DialectList([a, b]))
        return DialectList(result)
    raise DialectRuntimeError("'zip' expects two lists")


@native_function("unique_list", ["list"])
def std_unique_list(args, env, interp):
    lst = args[0]
    if isinstance(lst, DialectList):
        seen = []
        result = []
        for item in lst.value:
            key = format_value(item)
            if key not in seen:
                seen.append(key)
                result.append(item)
        return DialectList(result)
    raise DialectRuntimeError("'unique' expects a list")


@native_function("sum_list", ["list"])
def std_sum_list(args, env, interp):
    lst = args[0]
    if isinstance(lst, DialectList):
        total = sum(v.value for v in lst.value if isinstance(v, DialectNumber))
        return DialectNumber(total)
    raise DialectRuntimeError("'sum' expects a list of numbers")


@native_function("count_items", ["list", "item"])
def std_count_items(args, env, interp):
    lst = args[0]
    item = args[1]
    if isinstance(lst, DialectList):
        count = sum(1 for v in lst.value if v == item)
        return DialectNumber(count)
    raise DialectRuntimeError("'count' expects a list")


# ─── Registry ───

STDLIB_FUNCTIONS = {
    # Text
    "length": std_length,
    "upper": std_upper,
    "lower": std_lower,
    "trim": std_trim,
    "split": std_split,
    "join": std_join,
    "replace": std_replace,
    "find": std_find,
    "contains_text": std_contains_text,
    "starts_with": std_starts_with,
    "ends_with": std_ends_with,
    "repeat_text": std_repeat_text,
    "slice_text": std_slice_text,
    "char_at": std_char_at,
    "to_number": std_to_number,
    "to_text": std_to_text,
    "format": std_format,

    # List
    "add": std_add,
    "remove_item": std_remove_item,
    "insert": std_insert,
    "sort_list": std_sort_list,
    "reverse_list": std_reverse_list,
    "map_list": std_map_list,
    "filter_list": std_filter_list,
    "find_in_list": std_find_in_list,
    "contains_item": std_contains_item,
    "first": std_first,
    "last": std_last,
    "slice_list": std_slice_list,
    "flatten": std_flatten,
    "enumerate_list": std_enumerate_list,
    "zip_lists": std_zip_lists,
    "unique_list": std_unique_list,
    "sum_list": std_sum_list,
    "count_items": std_count_items,
    "range_list": std_range_list,

    # Map
    "keys": std_keys,
    "values": std_values,
    "has_key": std_has_key,
    "merge_maps": std_merge_maps,

    # Math
    "absolute": std_absolute,
    "round_number": std_round_number,
    "ceiling": std_ceiling,
    "floor_number": std_floor_number,
    "sqrt_number": std_sqrt_number,
    "power_number": std_power_number,
    "max_number": std_max_number,
    "min_number": std_min_number,
    "clamp": std_clamp,
    "random_number": std_random_number,
    "sin_number": std_sin_number,
    "cos_number": std_cos_number,
    "tan_number": std_tan_number,
    "log_number": std_log_number,

    # Types
    "type_of": std_type_of,
    "is_number": std_is_number,
    "is_text": std_is_text,
    "is_list": std_is_list,
    "is_map": std_is_map,
    "is_boolean": std_is_boolean,
    "is_nothing": std_is_nothing,

    # Files
    "read_file": std_read_file,
    "write_file": std_write_file,
    "append_file": std_append_file,
    "file_exists": std_file_exists,
    "list_files": std_list_files,
    "is_directory": std_is_directory,
    "create_directory": std_create_directory,
    "delete_file": std_delete_file,

    # HTTP
    "http_get": std_http_get,
    "http_post": std_http_post,
    "http_put": std_http_put,
    "http_delete": std_http_delete,

    # JSON
    "json_parse": std_json_parse,
    "json_stringify": std_json_stringify,

    # System
    "current_time": std_current_time,
    "sleep_seconds": std_sleep_seconds,
    "run_command": std_run_command,
    "get_environment": std_get_environment,
    "system_info": std_system_info,
    "exit_program": std_exit_program,
    "args_list": std_args_list,
    "print_value": std_print_value,
    "input_text": std_input_text,
}


def register_stdlib(env):
    """Register all standard library functions into an environment."""
    for name, fn in STDLIB_FUNCTIONS.items():
        dl_fn = DialectFunction(
            name=name,
            params=fn._dialect_params,
            body=None,
            closure=None,
            is_native=True,
            native_fn=fn
        )
        env.define(name, dl_fn)

    # Also register aliases
    env.define("length", env.get("length"))
    env.define("abs", env.get("absolute"))
    env.define("round", env.get("round_number"))
    env.define("ceil", env.get("ceiling"))
    env.define("floor", env.get("floor_number"))
    env.define("sqrt", env.get("sqrt_number"))
    env.define("pow", env.get("power_number"))
    env.define("max", env.get("max_number"))
    env.define("min", env.get("min_number"))
    env.define("random", env.get("random_number"))
    env.define("sin", env.get("sin_number"))
    env.define("cos", env.get("cos_number"))
    env.define("tan", env.get("tan_number"))
    env.define("log", env.get("log_number"))
    env.define("sort", env.get("sort_list"))
    env.define("reverse", env.get("reverse_list"))
    env.define("map", env.get("map_list"))
    env.define("filter", env.get("filter_list"))
    env.define("read", env.get("read_file"))
    env.define("write", env.get("write_file"))
    env.define("append", env.get("append_file"))
    env.define("exists", env.get("file_exists"))
    env.define("type", env.get("type_of"))
    env.define("time", env.get("current_time"))
    env.define("sleep", env.get("sleep_seconds"))
    env.define("input", env.get("input_text"))
    env.define("print", env.get("print_value"))
    env.define("range", env.get("range_list"))
    env.define("enumerate", env.get("enumerate_list"))
    env.define("zip", env.get("zip_lists"))
    env.define("unique", env.get("unique_list"))
    env.define("sum", env.get("sum_list"))
    env.define("count", env.get("count_items"))

    # Constants
    env.define("PI", DialectNumber(3.141592653589793))
    env.define("E", DialectNumber(2.718281828459045))
    env.define("NEWLINE", DialectString("\n"))
    env.define("TAB", DialectString("\t"))
