"""
Dialect Web Framework — Build web apps in Dialect! 🌐
Includes: HTTP Server, Router, Middleware, Templates, JSON API
"""

import json
import os
import threading
import urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler
from io import BytesIO

from dialect.runtime import (
    DialectValue, DialectNumber, DialectString, DialectBool, DialectNothing,
    DialectList, DialectMap, DialectFunction, DialectRuntimeError,
    to_dialect_value, to_python_value, format_value, is_truthy, Environment
)


class DialectWebRequest:
    """Represents an incoming HTTP request."""
    def __init__(self, method, path, headers, body, query_params, path_params=None):
        self.method = method
        self.path = path
        self.headers = headers
        self.body = body
        self.query_params = query_params
        self.path_params = path_params or {}
        self.json_body = None
        if body:
            try:
                self.json_body = json.loads(body)
            except (json.JSONDecodeError, TypeError):
                pass

    def to_dialect_map(self):
        return DialectMap({
            DialectString("method"): DialectString(self.method),
            DialectString("path"): DialectString(self.path),
            DialectString("headers"): DialectMap({
                DialectString(k): DialectString(v) for k, v in self.headers.items()
            }),
            DialectString("body"): DialectString(self.body or ""),
            DialectString("query"): DialectMap({
                DialectString(k): DialectString(v) for k, v in self.query_params.items()
            }),
            DialectString("params"): DialectMap({
                DialectString(k): DialectString(v) for k, v in self.path_params.items()
            }),
            DialectString("json"): to_dialect_value(self.json_body) if self.json_body else DialectNothing(),
        })


class DialectWebResponse:
    """Represents an HTTP response."""
    def __init__(self, status=200, body="", headers=None, content_type="text/html"):
        self.status = status
        self.body = body
        self.headers = headers or {}
        self.content_type = content_type


class DialectRouter:
    """URL router for the web framework."""
    def __init__(self):
        self.routes = []  # list of (method, pattern, handler_fn, interpreter)
        self.middleware = []  # list of middleware functions

    def add_route(self, method, pattern, handler_fn, interpreter):
        self.routes.append((method.upper(), pattern, handler_fn, interpreter))

    def add_middleware(self, middleware_fn, interpreter):
        self.middleware.append((middleware_fn, interpreter))

    def match_route(self, method, path):
        """Find a matching route for the given method and path."""
        for route_method, pattern, handler_fn, interpreter in self.routes:
            if route_method != method and route_method != "*":
                continue
            params = self._match_pattern(pattern, path)
            if params is not None:
                return handler_fn, interpreter, params
        return None, None, None

    def _match_pattern(self, pattern, path):
        """Match a URL pattern against a path, extracting parameters."""
        pattern_parts = pattern.strip("/").split("/")
        path_parts = path.strip("/").split("/")

        if len(pattern_parts) != len(path_parts):
            return None

        params = {}
        for pp, pa in zip(pattern_parts, path_parts):
            if pp.startswith(":"):
                params[pp[1:]] = pa
            elif pp != pa:
                return None

        return params


class DialectWebApp:
    """Main web application class."""

    def __init__(self, interpreter):
        self.router = DialectRouter()
        self.interpreter = interpreter
        self.static_dir = None
        self.template_dir = None
        self._server = None
        self._thread = None

    def get(self, path, handler_fn):
        self.router.add_route("GET", path, handler_fn, self.interpreter)

    def post(self, path, handler_fn):
        self.router.add_route("POST", path, handler_fn, self.interpreter)

    def put(self, path, handler_fn):
        self.router.add_route("PUT", path, handler_fn, self.interpreter)

    def delete(self, path, handler_fn):
        self.router.add_route("DELETE", path, handler_fn, self.interpreter)

    def use(self, middleware_fn):
        self.router.add_middleware(middleware_fn, self.interpreter)

    def set_static(self, directory):
        self.static_dir = directory

    def set_templates(self, directory):
        self.template_dir = directory

    def handle_request(self, method, path, headers, body):
        """Process an incoming request."""
        # Parse query params
        parsed = urllib.parse.urlparse(path)
        query_params = dict(urllib.parse.parse_qsl(parsed.query))
        clean_path = parsed.path

        request = DialectWebRequest(method, clean_path, headers, body, query_params)

        # Try to find a route
        handler_fn, interpreter, path_params = self.router.match_route(method, clean_path)

        if handler_fn:
            request.path_params = path_params
            return self._execute_handler(handler_fn, interpreter, request)

        # Try static files
        if self.static_dir and method == "GET":
            static_path = os.path.join(self.static_dir, clean_path.lstrip("/"))
            if os.path.isfile(static_path):
                return self._serve_static(static_path)

        return DialectWebResponse(404, json.dumps({"error": "Not Found"}),
                                  content_type="application/json")

    def _execute_handler(self, handler_fn, interpreter, request):
        """Execute a route handler function."""
        try:
            call_env = Environment(handler_fn.closure)
            if handler_fn.params:
                call_env.define(handler_fn.params[0][0], request.to_dialect_map())

            from dialect.runtime import DialectReturnSignal
            try:
                interpreter._execute_block(handler_fn.body, call_env)
                return DialectWebResponse(200, "")
            except DialectReturnSignal as ret:
                val = ret.value
                if isinstance(val, DialectMap):
                    status = int(val.value.get(DialectString("status"), DialectNumber(200)).value) if DialectString("status") in val.value else 200
                    body = format_value(val.value.get(DialectString("body"), DialectString("")))
                    ct = val.value.get(DialectString("content_type"), DialectString("text/html"))
                    content_type = format_value(ct)
                    return DialectWebResponse(status, body, content_type=content_type)
                elif isinstance(val, DialectString):
                    return DialectWebResponse(200, val.value)
                else:
                    return DialectWebResponse(200, format_value(val))
        except Exception as e:
            return DialectWebResponse(500, json.dumps({"error": str(e)}),
                                      content_type="application/json")

    def _serve_static(self, filepath):
        """Serve a static file."""
        content_types = {
            ".html": "text/html", ".css": "text/css", ".js": "application/javascript",
            ".json": "application/json", ".png": "image/png", ".jpg": "image/jpeg",
            ".gif": "image/gif", ".svg": "image/svg+xml", ".ico": "image/x-icon",
            ".woff": "font/woff", ".woff2": "font/woff2",
        }
        ext = os.path.splitext(filepath)[1].lower()
        ct = content_types.get(ext, "application/octet-stream")
        try:
            with open(filepath, "rb") as f:
                return DialectWebResponse(200, f.read().decode("utf-8", errors="replace"), content_type=ct)
        except Exception:
            return DialectWebResponse(404, "Not Found")


# ─── Template Engine ───

class DialectTemplateEngine:
    """Simple template engine for rendering HTML."""
    def __init__(self, template_dir):
        self.template_dir = template_dir

    def render(self, template_name, context=None):
        """Render a template with context variables."""
        if context is None:
            context = {}
        filepath = os.path.join(self.template_dir, template_name)
        if not os.path.exists(filepath):
            raise DialectRuntimeError(f"Template not found: {template_name}")

        with open(filepath, 'r', encoding='utf-8') as f:
            template = f.read()

        return self._process(template, context)

    def _process(self, template, context):
        """Process template syntax: {{variable}} and {% if %} / {% for %}"""
        import re

        # Handle {{ expression }}
        def replace_var(match):
            expr = match.group(1).strip()
            parts = expr.split(".")
            val = context
            for part in parts:
                if isinstance(val, dict):
                    val = val.get(part, "")
                elif isinstance(val, DialectMap):
                    val = val.value.get(DialectString(part), DialectNothing())
                    val = to_python_value(val)
                else:
                    val = ""
                    break
            return str(val) if val is not None else ""

        template = re.sub(r'\{\{\s*(.+?)\s*\}\}', replace_var, template)

        # Handle {% for item in list %} ... {% endfor %}
        def process_for(match):
            var_name = match.group(1).strip()
            list_name = match.group(2).strip()
            body = match.group(3)
            lst = context.get(list_name, [])
            if isinstance(lst, DialectList):
                lst = [to_python_value(v) for v in lst.value]
            result = []
            for item in lst:
                local_ctx = dict(context)
                local_ctx[var_name] = item
                result.append(self._process(body, local_ctx))
            return "".join(result)

        template = re.sub(
            r'\{%\s*for\s+(\w+)\s+in\s+(\w+)\s*%\}(.*?)\{%\s*endfor\s*%\}',
            process_for, template, flags=re.DOTALL
        )

        # Handle {% if condition %} ... {% else %} ... {% endif %}
        def process_if(match):
            cond_var = match.group(1).strip()
            then_body = match.group(2)
            else_body = match.group(3) or ""
            val = context.get(cond_var, False)
            if isinstance(val, DialectValue):
                val = is_truthy(val)
            if val:
                return self._process(then_body, context)
            else:
                return self._process(else_body, context)

        template = re.sub(
            r'\{%\s*if\s+(\w+)\s*%\}(.*?)(?:\{%\s*else\s*%\}(.*?))?\{%\s*endif\s*%\}',
            process_if, template, flags=re.DOTALL
        )

        return template


# ─── HTTP Server Handler ───

class DialectHTTPHandler(BaseHTTPRequestHandler):
    """HTTP request handler that delegates to the Dialect web app."""

    app = None  # Set by the server setup

    def log_message(self, format, *args):
        pass  # Suppress default logging

    def do_GET(self):
        self._handle("GET")

    def do_POST(self):
        self._handle("POST")

    def do_PUT(self):
        self._handle("PUT")

    def do_DELETE(self):
        self._handle("DELETE")

    def do_PATCH(self):
        self._handle("PATCH")

    def do_OPTIONS(self):
        self._handle("OPTIONS")

    def _handle(self, method):
        headers = dict(self.headers)
        body = ""

        if "Content-Length" in self.headers:
            length = int(self.headers["Content-Length"])
            body = self.rfile.read(length).decode("utf-8")

        response = self.app.handle_request(method, self.path, headers, body)

        self.send_response(response.status)
        self.send_header("Content-Type", response.content_type)
        for k, v in response.headers.items():
            self.send_header(k, v)
        self.end_headers()

        if isinstance(response.body, bytes):
            self.wfile.write(response.body)
        else:
            self.wfile.write(response.body.encode("utf-8"))


# ─── Dialect API Functions ───

_web_apps = {}


def web_create_app(args, env, interp):
    """Create a new web application."""
    app_id = str(len(_web_apps) + 1)
    app = DialectWebApp(interp)
    _web_apps[app_id] = app

    result = DialectMap({
        DialectString("id"): DialectString(app_id),
        DialectString("type"): DialectString("WebApp"),
    })
    return result


def web_get(args, env, interp):
    """Register a GET route: web_get(app, '/path', handler)"""
    app_map = args[0]
    path = args[1].value
    handler = args[2]
    app_id = app_map.value.get(DialectString("id"), DialectString("1")).value
    app = _web_apps.get(app_id)
    if app:
        app.get(path, handler)
    return DialectNothing()


def web_post(args, env, interp):
    """Register a POST route: web_post(app, '/path', handler)"""
    app_map = args[0]
    path = args[1].value
    handler = args[2]
    app_id = app_map.value.get(DialectString("id"), DialectString("1")).value
    app = _web_apps.get(app_id)
    if app:
        app.post(path, handler)
    return DialectNothing()


def web_put(args, env, interp):
    """Register a PUT route."""
    app_map = args[0]
    path = args[1].value
    handler = args[2]
    app_id = app_map.value.get(DialectString("id"), DialectString("1")).value
    app = _web_apps.get(app_id)
    if app:
        app.put(path, handler)
    return DialectNothing()


def web_delete(args, env, interp):
    """Register a DELETE route."""
    app_map = args[0]
    path = args[1].value
    handler = args[2]
    app_id = app_map.value.get(DialectString("id"), DialectString("1")).value
    app = _web_apps.get(app_id)
    if app:
        app.delete(path, handler)
    return DialectNothing()


def web_static(args, env, interp):
    """Set static file directory."""
    app_map = args[0]
    directory = args[1].value
    app_id = app_map.value.get(DialectString("id"), DialectString("1")).value
    app = _web_apps.get(app_id)
    if app:
        app.set_static(directory)
    return DialectNothing()


def web_templates(args, env, interp):
    """Set template directory."""
    app_map = args[0]
    directory = args[1].value
    app_id = app_map.value.get(DialectString("id"), DialectString("1")).value
    app = _web_apps.get(app_id)
    if app:
        app.set_templates(directory)
    return DialectNothing()


def web_listen(args, env, interp):
    """Start the web server: web_listen(app, port)"""
    app_map = args[0]
    port = int(args[1].value) if len(args) > 1 else 8080
    host = args[2].value if len(args) > 2 else "0.0.0.0"
    app_id = app_map.value.get(DialectString("id"), DialectString("1")).value
    app = _web_apps.get(app_id)

    if not app:
        raise DialectRuntimeError("Web app not found")

    DialectHTTPHandler.app = app
    server = HTTPServer((host, port), DialectHTTPHandler)
    app._server = server

    print(f"  🌐 Dialect Web Server running at http://{host}:{port}/")
    print(f"  Press Ctrl+C to stop\n")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n  🛑 Server stopped")
        server.server_close()

    return DialectNothing()


def web_listen_background(args, env, interp):
    """Start the web server in a background thread."""
    app_map = args[0]
    port = int(args[1].value) if len(args) > 1 else 8080
    host = args[2].value if len(args) > 2 else "0.0.0.0"
    app_id = app_map.value.get(DialectString("id"), DialectString("1")).value
    app = _web_apps.get(app_id)

    if not app:
        raise DialectRuntimeError("Web app not found")

    DialectHTTPHandler.app = app
    server = HTTPServer((host, port), DialectHTTPHandler)
    app._server = server

    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    app._thread = thread

    print(f"  🌐 Dialect Web Server running in background at http://{host}:{port}/")
    return DialectNothing()


def web_render(args, env, interp):
    """Render a template: web_render(template_dir, 'index.html', context_map)"""
    template_dir = args[0].value
    template_name = args[1].value
    context = {}

    if len(args) > 2 and isinstance(args[2], DialectMap):
        for k, v in args[2].value.items():
            context[format_value(k)] = to_python_value(v)

    engine = DialectTemplateEngine(template_dir)
    result = engine.render(template_name, context)
    return DialectString(result)


def web_json_response(args, env, interp):
    """Create a JSON response: web_json_response(data, status)"""
    data = args[0]
    status = int(args[1].value) if len(args) > 1 else 200
    return DialectMap({
        DialectString("status"): DialectNumber(status),
        DialectString("body"): DialectString(json.dumps(to_python_value(data), indent=2)),
        DialectString("content_type"): DialectString("application/json"),
    })


def web_html_response(args, env, interp):
    """Create an HTML response: web_html_response(html, status)"""
    html = args[0].value
    status = int(args[1].value) if len(args) > 1 else 200
    return DialectMap({
        DialectString("status"): DialectNumber(status),
        DialectString("body"): DialectString(html),
        DialectString("content_type"): DialectString("text/html"),
    })


def web_redirect(args, env, interp):
    """Create a redirect response: web_redirect('/new-location', status)"""
    url = args[0].value
    status = int(args[1].value) if len(args) > 1 else 302
    return DialectMap({
        DialectString("status"): DialectNumber(status),
        DialectString("body"): DialectString(f""),
        DialectString("content_type"): DialectString("text/html"),
        DialectString("headers"): DialectMap({
            DialectString("Location"): DialectString(url)
        }),
    })


# ─── Register Web Module ───

def register_web(env):
    """Register web framework functions into environment."""
    web_fns = {
        "web_app": web_create_app,
        "web_get": web_get,
        "web_post": web_post,
        "web_put": web_put,
        "web_delete": web_delete,
        "web_static": web_static,
        "web_templates": web_templates,
        "web_listen": web_listen,
        "web_listen_background": web_listen_background,
        "web_render": web_render,
        "web_json_response": web_json_response,
        "web_html_response": web_html_response,
        "web_redirect": web_redirect,
    }

    for name, fn in web_fns.items():
        dl_fn = DialectFunction(name=name, params=[], body=None, closure=None,
                                is_native=True, native_fn=fn)
        env.define(name, dl_fn)
