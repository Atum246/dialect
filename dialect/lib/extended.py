"""
Dialect Extended Standard Library — Crypto, Regex, CSV, YAML, Validation 🔐📝
"""

import hashlib
import hmac
import base64
import re
import csv
import io
import uuid
import secrets
import string
import random as _random

from dialect.runtime import (
    DialectValue, DialectNumber, DialectString, DialectBool, DialectNothing,
    DialectList, DialectMap, DialectFunction, DialectRuntimeError,
    to_dialect_value, to_python_value, format_value, Environment
)


# ═══════════════════════════════════
# 🔐 CRYPTOGRAPHY
# ═══════════════════════════════════

def crypto_md5(args, env, interp):
    """Hash text with MD5: crypto_md5('hello')"""
    return DialectString(hashlib.md5(args[0].value.encode()).hexdigest())


def crypto_sha256(args, env, interp):
    """Hash text with SHA-256: crypto_sha256('hello')"""
    return DialectString(hashlib.sha256(args[0].value.encode()).hexdigest())


def crypto_sha512(args, env, interp):
    """Hash text with SHA-512: crypto_sha512('hello')"""
    return DialectString(hashlib.sha512(args[0].value.encode()).hexdigest())


def crypto_hmac(args, env, interp):
    """Create HMAC: crypto_hmac('message', 'secret', 'sha256')"""
    message = args[0].value.encode()
    key = args[1].value.encode()
    algorithm = args[2].value if len(args) > 2 else "sha256"
    h = hmac.new(key, message, getattr(hashlib, algorithm))
    return DialectString(h.hexdigest())


def crypto_base64_encode(args, env, interp):
    """Encode to Base64: crypto_base64_encode('hello')"""
    encoded = base64.b64encode(args[0].value.encode()).decode()
    return DialectString(encoded)


def crypto_base64_decode(args, env, interp):
    """Decode from Base64: crypto_base64_decode('aGVsbG8=')"""
    try:
        decoded = base64.b64decode(args[0].value).decode()
        return DialectString(decoded)
    except Exception as e:
        raise DialectRuntimeError(f"Base64 decode error: {e}")


def crypto_uuid(args, env, interp):
    """Generate a UUID: crypto_uuid()"""
    return DialectString(str(uuid.uuid4()))


def crypto_random_string(args, env, interp):
    """Generate a random string: crypto_random_string(32)"""
    length = int(args[0].value) if args else 16
    chars = string.ascii_letters + string.digits
    result = ''.join(_random.choice(chars) for _ in range(length))
    return DialectString(result)


def crypto_random_bytes(args, env, interp):
    """Generate random bytes as hex: crypto_random_bytes(16)"""
    length = int(args[0].value) if args else 16
    return DialectString(secrets.token_hex(length))


# ═══════════════════════════════════
# 📝 REGEX
# ═══════════════════════════════════

def regex_match(args, env, interp):
    """Check if text matches pattern: regex_match('hello \\d+', 'hello 42')"""
    pattern = args[0].value
    text = args[1].value
    match = re.search(pattern, text)
    return DialectBool(match is not None)


def regex_find(args, env, interp):
    """Find first match: regex_find('\\d+', 'age is 42 years') → '42'"""
    pattern = args[0].value
    text = args[1].value
    match = re.search(pattern, text)
    return DialectString(match.group(0)) if match else DialectNothing()


def regex_find_all(args, env, interp):
    """Find all matches: regex_find_all('\\d+', 'a1 b2 c3') → ['1', '2', '3']"""
    pattern = args[0].value
    text = args[1].value
    matches = re.findall(pattern, text)
    return DialectList([DialectString(m) for m in matches])


def regex_replace(args, env, interp):
    """Replace matches: regex_replace('\\d+', 'a1b2', 'X') → 'aXbX'"""
    pattern = args[0].value
    text = args[1].value
    replacement = args[2].value
    result = re.sub(pattern, replacement, text)
    return DialectString(result)


def regex_split(args, env, interp):
    """Split by pattern: regex_split('[,;]', 'a,b;c') → ['a', 'b', 'c']"""
    pattern = args[0].value
    text = args[1].value
    parts = re.split(pattern, text)
    return DialectList([DialectString(p) for p in parts])


def regex_groups(args, env, interp):
    """Extract groups: regex_groups('(\\w+)@(\\w+)', 'user@host') → ['user', 'host']"""
    pattern = args[0].value
    text = args[1].value
    match = re.search(pattern, text)
    if match:
        return DialectList([DialectString(g) for g in match.groups()])
    return DialectNothing()


# ═══════════════════════════════════
# 📊 CSV
# ═══════════════════════════════════

def csv_parse(args, env, interp):
    """Parse CSV text: csv_parse('a,b\\n1,2') → list of lists"""
    text = args[0].value
    reader = csv.reader(io.StringIO(text))
    rows = []
    for row in reader:
        rows.append(DialectList([DialectString(cell) for cell in row]))
    return DialectList(rows)


def csv_parse_with_headers(args, env, interp):
    """Parse CSV with headers: csv_parse_with_headers('name,age\\nJohn,25') → list of maps"""
    text = args[0].value
    reader = csv.DictReader(io.StringIO(text))
    rows = []
    for row in reader:
        rows.append(DialectMap({
            DialectString(k): DialectString(v) for k, v in row.items()
        }))
    return DialectList(rows)


def csv_stringify(args, env, interp):
    """Convert list of lists to CSV: csv_stringify([['a','b'], ['1','2']])"""
    data = args[0]
    if not isinstance(data, DialectList):
        raise DialectRuntimeError("csv_stringify expects a list of lists")

    output = io.StringIO()
    writer = csv.writer(output)
    for row in data.value:
        if isinstance(row, DialectList):
            writer.writerow([format_value(cell) for cell in row.value])
        else:
            writer.writerow([format_value(row)])
    return DialectString(output.getvalue())


def csv_read_file(args, env, interp):
    """Read a CSV file: csv_read_file('data.csv') → list of maps"""
    path = args[0].value
    try:
        with open(path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            rows = []
            for row in reader:
                rows.append(DialectMap({
                    DialectString(k): DialectString(v) for k, v in row.items()
                }))
            return DialectList(rows)
    except Exception as e:
        raise DialectRuntimeError(f"CSV read error: {e}")


def csv_write_file(args, env, interp):
    """Write to CSV file: csv_write_file('out.csv', data, ['name','age'])"""
    path = args[0].value
    data = args[1]
    fieldnames = None
    if len(args) > 2 and isinstance(args[2], DialectList):
        fieldnames = [format_value(f) for f in args[2].value]

    try:
        with open(path, 'w', newline='', encoding='utf-8') as f:
            if not isinstance(data, DialectList) or not data.value:
                raise DialectRuntimeError("csv_write_file expects a non-empty list of maps")

            first = data.value[0]
            if isinstance(first, DialectMap):
                if not fieldnames:
                    fieldnames = [format_value(k) for k in first.value.keys()]
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                for row in data.value:
                    if isinstance(row, DialectMap):
                        writer.writerow({format_value(k): format_value(v) for k, v in row.value.items()})
        return DialectBool(True)
    except Exception as e:
        raise DialectRuntimeError(f"CSV write error: {e}")


# ═══════════════════════════════════
# ✅ VALIDATION
# ═══════════════════════════════════

def validate_email(args, env, interp):
    """Validate email format: validate_email('user@example.com') → true"""
    text = args[0].value
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return DialectBool(bool(re.match(pattern, text)))


def validate_url(args, env, interp):
    """Validate URL format: validate_url('https://example.com') → true"""
    text = args[0].value
    pattern = r'^https?://[^\s/$.?#].[^\s]*$'
    return DialectBool(bool(re.match(pattern, text)))


def validate_number(args, env, interp):
    """Check if text is a valid number: validate_number('42.5') → true"""
    text = args[0].value
    try:
        float(text)
        return DialectBool(True)
    except ValueError:
        return DialectBool(False)


def validate_ip(args, env, interp):
    """Validate IP address: validate_ip('192.168.1.1') → true"""
    text = args[0].value
    parts = text.split('.')
    if len(parts) != 4:
        return DialectBool(False)
    try:
        return DialectBool(all(0 <= int(p) <= 255 for p in parts))
    except ValueError:
        return DialectBool(False)


def validate_in_range(args, env, interp):
    """Check if value is in range: validate_in_range(5, 1, 10) → true"""
    val = args[0].value
    min_val = args[1].value
    max_val = args[2].value
    return DialectBool(min_val <= val <= max_val)


def validate_required(args, env, interp):
    """Check if value is not empty: validate_required('hello') → true"""
    val = args[0]
    if isinstance(val, DialectNothing):
        return DialectBool(False)
    if isinstance(val, DialectString):
        return DialectBool(len(val.value.strip()) > 0)
    if isinstance(val, (DialectList, DialectMap)):
        return DialectBool(len(val.value) > 0)
    return DialectBool(True)


# ═══════════════════════════════════
# 🧰 UTILITIES
# ═══════════════════════════════════

def util_slug(args, env, interp):
    """Convert text to URL slug: util_slug('Hello World!') → 'hello-world'"""
    text = args[0].value.lower()
    text = re.sub(r'[^\w\s-]', '', text)
    text = re.sub(r'[-\s]+', '-', text)
    return DialectString(text.strip('-'))


def util_pluralize(args, env, interp):
    """Simple pluralize: util_pluralize('cat', 2) → 'cats'"""
    word = args[0].value
    count = int(args[1].value) if len(args) > 1 else 0
    if count == 1:
        return DialectString(word)
    if word.endswith('s') or word.endswith('x') or word.endswith('z'):
        return DialectString(word + 'es')
    if word.endswith('y') and word[-2] not in 'aeiou':
        return DialectString(word[:-1] + 'ies')
    return DialectString(word + 's')


def util_truncate(args, env, interp):
    """Truncate text: util_truncate('Hello World', 5) → 'Hello...'"""
    text = args[0].value
    max_len = int(args[1].value)
    suffix = args[2].value if len(args) > 2 else "..."
    if len(text) <= max_len:
        return DialectString(text)
    return DialectString(text[:max_len] + suffix)


def util_pad(args, env, interp):
    """Pad text: util_pad('42', 5, '0') → '00042'"""
    text = args[0].value
    width = int(args[1].value)
    char = args[2].value if len(args) > 2 else " "
    return DialectString(text.rjust(width, char))


def util_levenshtein(args, env, interp):
    """Calculate Levenshtein distance: util_levenshtein('kitten', 'sitting') → 3"""
    s1 = args[0].value
    s2 = args[1].value
    if len(s1) < len(s2):
        return util_levenshtein([args[1], args[0]], env, interp)
    if len(s2) == 0:
        return DialectNumber(len(s1))
    prev_row = range(len(s2) + 1)
    for i, c1 in enumerate(s1):
        curr_row = [i + 1]
        for j, c2 in enumerate(s2):
            insertions = prev_row[j + 1] + 1
            deletions = curr_row[j] + 1
            substitutions = prev_row[j] + (c1 != c2)
            curr_row.append(min(insertions, deletions, substitutions))
        prev_row = curr_row
    return DialectNumber(prev_row[-1])


def util_word_count(args, env, interp):
    """Count words: util_word_count('Hello World') → 2"""
    text = args[0].value
    return DialectNumber(len(text.split()))


def util_char_count(args, env, interp):
    """Count characters (no spaces): util_char_count('Hello World') → 10"""
    text = args[0].value
    return DialectNumber(len(text.replace(' ', '')))


def util_reverse_text(args, env, interp):
    """Reverse text: util_reverse_text('hello') → 'olleh'"""
    return DialectString(args[0].value[::-1])


def util_shuffle_list(args, env, interp):
    """Shuffle a list: util_shuffle_list([1,2,3]) → [2,3,1]"""
    lst = args[0]
    if isinstance(lst, DialectList):
        import copy
        items = copy.copy(lst.value)
        _random.shuffle(items)
        return DialectList(items)
    raise DialectRuntimeError("shuffle expects a list")


# ═══════════════════════════════════
# 📅 DATE/TIME
# ═══════════════════════════════════

def date_now(args, env, interp):
    """Get current date/time: date_now() → map with year, month, day, etc."""
    from datetime import datetime
    now = datetime.now()
    return DialectMap({
        DialectString("year"): DialectNumber(now.year),
        DialectString("month"): DialectNumber(now.month),
        DialectString("day"): DialectNumber(now.day),
        DialectString("hour"): DialectNumber(now.hour),
        DialectString("minute"): DialectNumber(now.minute),
        DialectString("second"): DialectNumber(now.second),
        DialectString("timestamp"): DialectNumber(now.timestamp()),
        DialectString("iso"): DialectString(now.isoformat()),
    })


def date_format(args, env, interp):
    """Format timestamp: date_format(timestamp, '%Y-%m-%d') → '2024-01-15'"""
    from datetime import datetime
    ts = args[0].value
    fmt = args[1].value if len(args) > 1 else "%Y-%m-%d %H:%M:%S"
    dt = datetime.fromtimestamp(ts)
    return DialectString(dt.strftime(fmt))


def date_parse(args, env, interp):
    """Parse date string: date_parse('2024-01-15', '%Y-%m-%d') → timestamp"""
    from datetime import datetime
    text = args[0].value
    fmt = args[1].value if len(args) > 1 else "%Y-%m-%d"
    try:
        dt = datetime.strptime(text, fmt)
        return DialectNumber(dt.timestamp())
    except ValueError as e:
        raise DialectRuntimeError(f"Date parse error: {e}")


# ═══════════════════════════════════
# 📋 ENV/CONFIG
# ═══════════════════════════════════

def env_load(args, env, interp):
    """Load .env file: env_load('.env')"""
    path = args[0].value if args else ".env"
    try:
        with open(path, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, _, value = line.partition('=')
                    os.environ[key.strip()] = value.strip().strip('"').strip("'")
        return DialectBool(True)
    except FileNotFoundError:
        return DialectBool(False)


def env_get_all(args, env, interp):
    """Get all environment variables as a map."""
    return DialectMap({
        DialectString(k): DialectString(v) for k, v in os.environ.items()
    })


# ═══════════════════════════════════
# REGISTER
# ═══════════════════════════════════

def register_extended(env):
    """Register all extended stdlib functions."""
    all_fns = {
        # Crypto
        "crypto_md5": crypto_md5,
        "crypto_sha256": crypto_sha256,
        "crypto_sha512": crypto_sha512,
        "crypto_hmac": crypto_hmac,
        "crypto_base64_encode": crypto_base64_encode,
        "crypto_base64_decode": crypto_base64_decode,
        "crypto_uuid": crypto_uuid,
        "crypto_random_string": crypto_random_string,
        "crypto_random_bytes": crypto_random_bytes,
        # Regex
        "regex_match": regex_match,
        "regex_find": regex_find,
        "regex_find_all": regex_find_all,
        "regex_replace": regex_replace,
        "regex_split": regex_split,
        "regex_groups": regex_groups,
        # CSV
        "csv_parse": csv_parse,
        "csv_parse_with_headers": csv_parse_with_headers,
        "csv_stringify": csv_stringify,
        "csv_read_file": csv_read_file,
        "csv_write_file": csv_write_file,
        # Validation
        "validate_email": validate_email,
        "validate_url": validate_url,
        "validate_number": validate_number,
        "validate_ip": validate_ip,
        "validate_in_range": validate_in_range,
        "validate_required": validate_required,
        # Utilities
        "slug": util_slug,
        "pluralize": util_pluralize,
        "truncate": util_truncate,
        "pad": util_pad,
        "levenshtein": util_levenshtein,
        "word_count": util_word_count,
        "char_count": util_char_count,
        "reverse_text": util_reverse_text,
        "shuffle_list": util_shuffle_list,
        # Date/Time
        "date_now": date_now,
        "date_format": date_format,
        "date_parse": date_parse,
        # Env
        "env_load": env_load,
        "env_get_all": env_get_all,
    }

    for name, fn in all_fns.items():
        dl_fn = DialectFunction(name=name, params=[], body=None, closure=None,
                                is_native=True, native_fn=fn)
        env.define(name, dl_fn)

    # Aliases
    env.define("uuid", env.get("crypto_uuid"))
    env.define("md5", env.get("crypto_md5"))
    env.define("sha256", env.get("crypto_sha256"))
    env.define("b64encode", env.get("crypto_base64_encode"))
    env.define("b64decode", env.get("crypto_base64_decode"))
