"""
Interactive REPL for the Dialect programming language.
"""

import sys
import os
import readline  # For arrow key history

from .lexer import tokenize, LexerError
from .parser import parse, ParserError
from .interpreter import Interpreter, DialectError
from .runtime import format_value, DialectNothing
from . import __version__


LOGO = r"""
    ____  _       __     ____  __    ______   ________
   / __ \(_)___ _/ /_   / __ \/ /   / ____/  /  _/ __ \
  / / / / / __ `/ __/  / / / / /   / /       / // / / /
 / /_/ / / /_/ / /_   / /_/ / /___/ /___   _/ // /_/ /
/_____/_/\__,_/\__/  /_____/_____/\____/  /___/_____/

    🗣️  A programming language that reads like English
    Version {version}
""".format(version=__version__)


def print_welcome():
    print(LOGO)
    print("  Type your code and press Enter. Type 'exit' or 'quit' to leave.")
    print("  Type 'help' for commands. Use Up/Down arrows for history.")
    print("  Lines ending with 'do', 'then', or ':' start multi-line mode.")
    print("  End multi-line blocks with 'done' or 'end'.\n")


HELP_TEXT = """
  ╔══════════════════════════════════════════════════════════════╗
  ║                    Dialect REPL Commands                    ║
  ╠══════════════════════════════════════════════════════════════╣
  ║  help          Show this help message                       ║
  ║  exit / quit   Exit the REPL                               ║
  ║  clear         Clear the screen                             ║
  ║  vars          Show all defined variables                   ║
  ║  version       Show Dialect version                         ║
  ║  examples      Show example code snippets                   ║
  ╠══════════════════════════════════════════════════════════════╣
  ║                    Quick Syntax Reference                   ║
  ╠══════════════════════════════════════════════════════════════╣
  ║  set x to 5              Declare a variable                 ║
  ║  the name is "John"      Declare with 'the...is'            ║
  ║  fix pi to 3.14          Declare a constant                 ║
  ║  say "Hello"             Print output                       ║
  ║  if x > 5, then ...      Conditional                        ║
  ║  for each item in list    Loop over list                    ║
  ║  while condition, do ...  While loop                        ║
  ║  to greet(name) do ...  Define a function                  ║
  ║  a Dog is defined as:    Define a class                     ║
  ║  read from "file.txt"    Read a file                        ║
  ║  write "data" to "f.txt" Write to file                      ║
  ╚══════════════════════════════════════════════════════════════╝
"""

EXAMPLES = """
  ╔══════════════════════════════════════════════════════════════╗
  ║                    Example Snippets                         ║
  ╠══════════════════════════════════════════════════════════════╣
  ║                                                              ║
  ║  // Variables                                                ║
  ║  set name to "World"                                         ║
  ║  say "Hello, " + name + "!"                                  ║
  ║                                                              ║
  ║  // Lists                                                    ║
  ║  set fruits to ["apple", "banana", "cherry"]                 ║
  ║  for each fruit in fruits                                    ║
  ║      say fruit                                               ║
  ║  done                                                        ║
  ║                                                              ║
  ║  // Functions                                                ║
  ║  to greet(name) do                                           ║
  ║      say "Hello, " + name + "!"                              ║
  ║  done                                                        ║
  ║  greet("Neo")                                                ║
  ║                                                              ║
  ║  // Classes                                                  ║
  ║  a Dog is defined as:                                        ║
  ║      has: name, breed                                        ║
  ║      to init(n, b) do                                        ║
  ║          set this.name to n                                  ║
  ║          set this.breed to b                                 ║
  ║      done                                                    ║
  ║      to speak() do                                           ║
  ║          say this.name + " says Woof!"                       ║
  ║      done                                                    ║
  ║  done                                                        ║
  ║  set rex to new Dog("Rex", "Husky")                          ║
  ║  rex.speak()                                                 ║
  ║                                                              ║
  ╚══════════════════════════════════════════════════════════════╝
"""


def is_multiline_start(line):
    """Check if a line starts a multi-line block."""
    stripped = line.strip().lower()
    # Ends with do/then/:/as: — start multi-line
    if stripped.endswith((' do', ' then', ':')):
        return True
    # Starts with multi-line constructs
    if stripped.startswith(('if ', 'while ', 'for ', 'repeat ', 'to ', 'a ', 'be careful')):
        if not stripped.endswith(('.', ';')):
            return True
    return False


def is_multiline_end(line):
    """Check if a line ends a multi-line block."""
    stripped = line.strip().lower()
    return stripped in ('done', 'end', 'end.')


def run_repl():
    """Run the interactive REPL."""
    print_welcome()

    interpreter = Interpreter("<repl>")
    history = []

    while True:
        try:
            # Get input
            if not history or not hasattr(run_repl, '_multiline'):
                try:
                    line = input("🗣️  > ")
                except EOFError:
                    print("\nGoodbye! 👋")
                    break
            else:
                try:
                    line = input("     ... ")
                except EOFError:
                    print("\nGoodbye! 👋")
                    break

            # Handle empty lines
            if not line.strip():
                if hasattr(run_repl, '_multiline'):
                    continue
                continue

            stripped = line.strip().lower()

            # Handle commands
            if not hasattr(run_repl, '_multiline'):
                if stripped in ('exit', 'quit', 'q'):
                    print("Goodbye! 👋")
                    break
                if stripped == 'help':
                    print(HELP_TEXT)
                    continue
                if stripped == 'clear':
                    os.system('clear' if os.name != 'nt' else 'cls')
                    print_welcome()
                    continue
                if stripped == 'vars':
                    print("\n  📋 Variables:")
                    for name, val in interpreter.env.bindings.items():
                        if not name.startswith('__'):
                            print(f"    {name} = {format_value(val)}")
                    print()
                    continue
                if stripped == 'version':
                    print(f"  Dialect v{__version__}")
                    continue
                if stripped == 'examples':
                    print(EXAMPLES)
                    continue

            # Multi-line handling
            if not hasattr(run_repl, '_multiline'):
                if is_multiline_start(line):
                    run_repl._multiline = [line]
                    continue
                # Single line execution
                code = line
            else:
                if is_multiline_end(line):
                    run_repl._multiline.append(line)
                    code = '\n'.join(run_repl._multiline)
                    del run_repl._multiline
                else:
                    run_repl._multiline.append(line)
                    continue

            # Execute
            history.append(code)
            try:
                tokens = tokenize(code, "<repl>")
                ast = parse(tokens, "<repl>")
                result = interpreter.interpret(ast)
                if result is not None and not isinstance(result, DialectNothing):
                    print(f"  => {format_value(result)}")
            except LexerError as e:
                print(f"  ❌ {e}")
            except ParserError as e:
                print(f"  ❌ {e}")
            except DialectError as e:
                print(f"  {e}")
            except Exception as e:
                print(f"  ❌ Unexpected error: {e}")

        except KeyboardInterrupt:
            if hasattr(run_repl, '_multiline'):
                del run_repl._multiline
                print("\n  (block cancelled)")
            else:
                print("\n  (use 'exit' to quit)")
            continue


if __name__ == "__main__":
    run_repl()
