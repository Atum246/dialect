"""
CLI entry point for the Dialect programming language.
"""

import sys
import os

from . import __version__, __language__
from .interpreter import run, DialectError
from .lexer import LexerError
from .parser import ParserError
from .repl import run_repl
from .packages import dpm_main


LOGO = r"""
    ____  _       __     ____  __    ______   ________
   / __ \(_)___ _/ /_   / __ \/ /   / ____/  /  _/ __ \
  / / / / / __ `/ __/  / / / / /   / /       / // / / /
 / /_/ / / /_/ / /_   / /_/ / /___/ /___   _/ // /_/ /
/_____/_/\__,_/\__/  /_____/_____/\____/  /___/_____/
"""

SHORT_LOGO = "🗣️  Dialect v" + __version__


def usage():
    print(f"""
{LOGO}
  A programming language that reads like English 🗣️
  Version {__version__}

  Core Commands:
    dialect <file.dl>              Run a Dialect file
    dialect run <file.dl>          Run a Dialect file
    dialect repl                   Start interactive REPL
    dialect check <file.dl>        Check a file for errors
    dialect version                Show version info
    dialect help                   Show this help

  Project Commands:
    dialect init [name]            Initialize a new project
    dialect install <package>      Install a package
    dialect uninstall <package>    Uninstall a package
    dialect list                   List installed packages
    dialect create <name>          Create a new package
    dialect run-script <script>    Run a script from dialect.json
    dialect test                   Run project tests
    dialect build                  Build the project
    dialect publish                Publish a package

  Examples:
    dialect hello.dl
    dialect run myapp.dl
    dialect repl
    dialect init myproject
    dialect install web
    dialect test

  File extension: .dl
""")


def run_file(filepath):
    """Run a .dl file."""
    if not os.path.exists(filepath):
        print(f"\n  ❌ File not found: {filepath}")
        sys.exit(1)

    if not filepath.endswith('.dl'):
        print(f"\n  ⚠️  Warning: File doesn't have .dl extension")

    with open(filepath, 'r', encoding='utf-8') as f:
        source = f.read()

    try:
        result = run(source, filepath)
    except LexerError as e:
        print(f"\n  ❌ Lexer Error\n  {e}\n")
        sys.exit(1)
    except ParserError as e:
        print(f"\n  ❌ Parse Error\n  {e}\n")
        sys.exit(1)
    except DialectError as e:
        print(e)
        sys.exit(1)
    except Exception as e:
        print(f"\n  ❌ Internal Error: {e}\n")
        sys.exit(1)


def check_file(filepath):
    """Check a file for errors without running it."""
    if not os.path.exists(filepath):
        print(f"\n  ❌ File not found: {filepath}")
        sys.exit(1)

    with open(filepath, 'r', encoding='utf-8') as f:
        source = f.read()

    from .lexer import tokenize
    from .parser import parse

    try:
        tokens = tokenize(source, filepath)
        ast = parse(tokens, filepath)
        lines = source.count('\n') + 1
        print(f"\n  ✅ {filepath}: OK ({lines} lines, {len(tokens)} tokens)")
        print(f"  Statements: {len(ast.statements)}")
    except LexerError as e:
        print(f"\n  ❌ Lexer Error\n  {e}\n")
        sys.exit(1)
    except ParserError as e:
        print(f"\n  ❌ Parse Error\n  {e}\n")
        sys.exit(1)


def new_project(name):
    """Create a new Dialect project."""
    if os.path.exists(name):
        print(f"\n  ❌ Directory '{name}' already exists")
        sys.exit(1)

    os.makedirs(name)

    main_file = os.path.join(name, "main.dl")
    with open(main_file, 'w', encoding='utf-8') as f:
        f.write(f'''// {name} - A Dialect Program
// Created with Dialect v{__version__}

say "Hello from {name}!"
say "Welcome to Dialect! 🗣️"

// Your code goes here
set message to "Let's build something awesome!"
say message
''')

    readme = os.path.join(name, "README.md")
    with open(readme, 'w', encoding='utf-8') as f:
        f.write(f'''# {name}

A project built with [Dialect](https://github.com/dialect-lang/dialect) 🗣️

## Running

```bash
dialect {name}/main.dl
```

## About Dialect

Dialect is a programming language that reads like English.
''')

    print(f"\n  ✅ Created project '{name}'")
    print(f"  📁 {name}/")
    print(f"    📄 main.dl    (main program)")
    print(f"    📄 README.md  (documentation)")
    print(f"\n  Run it with: dialect {name}/main.dl\n")


def main():
    """Main CLI entry point."""
    args = sys.argv[1:]

    if not args or args[0] in ('help', '--help', '-h'):
        usage()
        return

    if args[0] in ('version', '--version', '-v'):
        print(f"Dialect v{__version__}")
        return

    if args[0] == 'repl':
        run_repl()
        return

    if args[0] == 'run':
        if len(args) < 2:
            print("  ❌ Usage: dialect run <file.dl>")
            sys.exit(1)
        run_file(args[1])
        return

    if args[0] == 'check':
        if len(args) < 2:
            print("  ❌ Usage: dialect check <file.dl>")
            sys.exit(1)
        check_file(args[1])
        return

    if args[0] == 'new':
        if len(args) < 2:
            print("  ❌ Usage: dialect new <project-name>")
            sys.exit(1)
        new_project(args[1])
        return

    # Package manager commands
    if args[0] in ('init', 'install', 'i', 'uninstall', 'remove', 'rm',
                    'list', 'ls', 'search', 'create', 'run-script',
                    'test', 'build', 'publish'):
        dpm_main(args)
        return

    # Default: treat first arg as a file to run
    filepath = args[0]
    if os.path.exists(filepath):
        run_file(filepath)
    else:
        print(f"\n  ❌ Unknown command or file not found: '{filepath}'")
        print("  Try: dialect help\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
