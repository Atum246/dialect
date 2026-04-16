"""
Dialect Database Module — SQLite Integration 🗄️
"""

import sqlite3
import os
import json

from dialect.runtime import (
    DialectValue, DialectNumber, DialectString, DialectBool, DialectNothing,
    DialectList, DialectMap, DialectFunction, DialectRuntimeError,
    to_dialect_value, to_python_value, format_value, Environment
)

# Global connection pool
_connections = {}


def _row_to_map(cursor, row):
    """Convert a SQLite row to a Dialect map."""
    if row is None:
        return DialectNothing()
    columns = [desc[0] for desc in cursor.description]
    result = {}
    for col, val in zip(columns, row):
        if val is None:
            result[DialectString(col)] = DialectNothing()
        elif isinstance(val, (int, float)):
            result[DialectString(col)] = DialectNumber(val)
        elif isinstance(val, bytes):
            result[DialectString(col)] = DialectString(val.decode("utf-8", errors="replace"))
        else:
            result[DialectString(col)] = DialectString(str(val))
    return DialectMap(result)


def db_connect(args, env, interp):
    """Connect to a SQLite database: db_connect('mydb.db') → connection"""
    path = args[0].value
    conn_id = str(len(_connections) + 1)
    try:
        conn = sqlite3.connect(path)
        conn.row_factory = None
        _connections[conn_id] = conn
        return DialectMap({
            DialectString("id"): DialectString(conn_id),
            DialectString("path"): DialectString(path),
            DialectString("type"): DialectString("Database"),
        })
    except Exception as e:
        raise DialectRuntimeError(f"Database connection error: {e}")


def db_close(args, env, interp):
    """Close a database connection."""
    conn_map = args[0]
    conn_id = conn_map.value.get(DialectString("id")).value
    conn = _connections.get(conn_id)
    if conn:
        conn.close()
        del _connections[conn_id]
    return DialectBool(True)


def db_execute(args, env, interp):
    """Execute a SQL statement: db_execute(conn, 'CREATE TABLE ...')"""
    conn_map = args[0]
    sql = args[1].value
    params = []
    if len(args) > 2 and isinstance(args[2], DialectList):
        params = [to_python_value(v) for v in args[2].value]

    conn_id = conn_map.value.get(DialectString("id")).value
    conn = _connections.get(conn_id)
    if not conn:
        raise DialectRuntimeError("Database connection not found")

    try:
        cursor = conn.cursor()
        cursor.execute(sql, params)
        conn.commit()
        return DialectMap({
            DialectString("rows_affected"): DialectNumber(cursor.rowcount),
            DialectString("last_id"): DialectNumber(cursor.lastrowid or 0),
        })
    except Exception as e:
        raise DialectRuntimeError(f"SQL error: {e}")


def db_query(args, env, interp):
    """Query the database: db_query(conn, 'SELECT * FROM users') → list of maps"""
    conn_map = args[0]
    sql = args[1].value
    params = []
    if len(args) > 2 and isinstance(args[2], DialectList):
        params = [to_python_value(v) for v in args[2].value]

    conn_id = conn_map.value.get(DialectString("id")).value
    conn = _connections.get(conn_id)
    if not conn:
        raise DialectRuntimeError("Database connection not found")

    try:
        cursor = conn.cursor()
        cursor.execute(sql, params)
        rows = cursor.fetchall()
        result = [_row_to_map(cursor, row) for row in rows]
        return DialectList(result)
    except Exception as e:
        raise DialectRuntimeError(f"SQL error: {e}")


def db_query_one(args, env, interp):
    """Query and return first result: db_query_one(conn, 'SELECT * FROM users WHERE id = ?', [1])"""
    conn_map = args[0]
    sql = args[1].value
    params = []
    if len(args) > 2 and isinstance(args[2], DialectList):
        params = [to_python_value(v) for v in args[2].value]

    conn_id = conn_map.value.get(DialectString("id")).value
    conn = _connections.get(conn_id)
    if not conn:
        raise DialectRuntimeError("Database connection not found")

    try:
        cursor = conn.cursor()
        cursor.execute(sql, params)
        row = cursor.fetchone()
        return _row_to_map(cursor, row) if row else DialectNothing()
    except Exception as e:
        raise DialectRuntimeError(f"SQL error: {e}")


def db_insert(args, env, interp):
    """Insert a row: db_insert(conn, 'users', {'name': 'John', 'age': 25}) → id"""
    conn_map = args[0]
    table = args[1].value
    data = args[2]

    if not isinstance(data, DialectMap):
        raise DialectRuntimeError("db_insert expects a map of column values")

    columns = []
    values = []
    placeholders = []
    for k, v in data.value.items():
        columns.append(format_value(k))
        values.append(to_python_value(v))
        placeholders.append("?")

    sql = f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({', '.join(placeholders)})"

    conn_id = conn_map.value.get(DialectString("id")).value
    conn = _connections.get(conn_id)
    if not conn:
        raise DialectRuntimeError("Database connection not found")

    try:
        cursor = conn.cursor()
        cursor.execute(sql, values)
        conn.commit()
        return DialectNumber(cursor.lastrowid or 0)
    except Exception as e:
        raise DialectRuntimeError(f"Insert error: {e}")


def db_update(args, env, interp):
    """Update rows: db_update(conn, 'users', {'name': 'Jane'}, 'id = ?', [1]) → rows_affected"""
    conn_map = args[0]
    table = args[1].value
    data = args[2]
    where = args[3].value if len(args) > 3 else "1=1"
    params = []
    if len(args) > 4 and isinstance(args[4], DialectList):
        params = [to_python_value(v) for v in args[4].value]

    if not isinstance(data, DialectMap):
        raise DialectRuntimeError("db_update expects a map of column values")

    set_parts = []
    set_values = []
    for k, v in data.value.items():
        set_parts.append(f"{format_value(k)} = ?")
        set_values.append(to_python_value(v))

    sql = f"UPDATE {table} SET {', '.join(set_parts)} WHERE {where}"
    all_params = set_values + params

    conn_id = conn_map.value.get(DialectString("id")).value
    conn = _connections.get(conn_id)
    if not conn:
        raise DialectRuntimeError("Database connection not found")

    try:
        cursor = conn.cursor()
        cursor.execute(sql, all_params)
        conn.commit()
        return DialectNumber(cursor.rowcount)
    except Exception as e:
        raise DialectRuntimeError(f"Update error: {e}")


def db_delete(args, env, interp):
    """Delete rows: db_delete(conn, 'users', 'id = ?', [1]) → rows_affected"""
    conn_map = args[0]
    table = args[1].value
    where = args[2].value if len(args) > 2 else "1=1"
    params = []
    if len(args) > 3 and isinstance(args[3], DialectList):
        params = [to_python_value(v) for v in args[3].value]

    sql = f"DELETE FROM {table} WHERE {where}"

    conn_id = conn_map.value.get(DialectString("id")).value
    conn = _connections.get(conn_id)
    if not conn:
        raise DialectRuntimeError("Database connection not found")

    try:
        cursor = conn.cursor()
        cursor.execute(sql, params)
        conn.commit()
        return DialectNumber(cursor.rowcount)
    except Exception as e:
        raise DialectRuntimeError(f"Delete error: {e}")


def db_tables(args, env, interp):
    """List all tables: db_tables(conn) → list of table names"""
    conn_map = args[0]
    conn_id = conn_map.value.get(DialectString("id")).value
    conn = _connections.get(conn_id)
    if not conn:
        raise DialectRuntimeError("Database connection not found")

    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
    rows = cursor.fetchall()
    return DialectList([DialectString(r[0]) for r in rows])


def db_schema(args, env, interp):
    """Get table schema: db_schema(conn, 'users') → list of column info"""
    conn_map = args[0]
    table = args[1].value
    conn_id = conn_map.value.get(DialectString("id")).value
    conn = _connections.get(conn_id)
    if not conn:
        raise DialectRuntimeError("Database connection not found")

    cursor = conn.cursor()
    cursor.execute(f"PRAGMA table_info({table})")
    rows = cursor.fetchall()
    result = []
    for row in rows:
        result.append(DialectMap({
            DialectString("name"): DialectString(row[1]),
            DialectString("type"): DialectString(row[2] or "TEXT"),
            DialectString("not_null"): DialectBool(bool(row[3])),
            DialectString("primary_key"): DialectBool(bool(row[5])),
        }))
    return DialectList(result)


# ─── Register ───

def register_db(env):
    """Register database functions."""
    db_fns = {
        "db_connect": db_connect,
        "db_close": db_close,
        "db_execute": db_execute,
        "db_query": db_query,
        "db_query_one": db_query_one,
        "db_insert": db_insert,
        "db_update": db_update,
        "db_delete": db_delete,
        "db_tables": db_tables,
        "db_schema": db_schema,
    }
    for name, fn in db_fns.items():
        dl_fn = DialectFunction(name=name, params=[], body=None, closure=None,
                                is_native=True, native_fn=fn)
        env.define(name, dl_fn)
