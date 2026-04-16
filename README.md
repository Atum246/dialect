# Dialect 🗣️

**A programming language that reads like English.**

```
    ____  _       __     ____  __    ______   ________
   / __ \(_)___ _/ /_   / __ \/ /   / ____/  /  _/ __ \
  / / / / / __ `/ __/  / / / / /   / /       / // / / /
 / /_/ / / /_/ / /_   / /_/ / /___/ /___   _/ // /_/ /
/_____/_/\__,_/\__/  /_____/_____/\____/  /___/_____/
```

## What is Dialect?

Dialect is a fully-featured interpreted programming language designed to read like natural English. No cryptic syntax. No memorizing symbols. Just write what you mean.

```dialect
// Variables
set name to "John"
the age is 25

// Output
say "Hello, " + name + "!"

// Conditions
if age > 18, then
    say "You're an adult! 🎉"
otherwise
    say "You're a minor"
done

// Loops
for each fruit in ["apple", "banana", "cherry"]
    say "I love " + fruit + "!"
done

// Functions
to greet(person) do
    say "Hello, " + person + "! 👋"
done
greet("World")

// Classes
a Dog is defined as:
    has: name, breed
    to init(name, breed) do
        set this.name to name
        set this.breed to breed
    done
    to speak() do
        say this.name + " says Woof! 🐕"
    done
done
set rex to new Dog("Rex", "Husky")
rex.speak()
```

## Installation

```bash
# Clone and set up
git clone https://github.com/dialect-lang/dialect.git
cd dialect
ln -sf $(pwd)/bin/dialect /usr/local/bin/dialect

# Verify
dialect version
```

## Quick Start

```bash
# Run a file
dialect hello.dl

# Start the REPL
dialect repl

# Create a new project
dialect new myproject

# Check a file for errors
dialect check program.dl
```

## Features

### Core Language
- ✅ Variables (`set`, `the...is`, `fix` for constants)
- ✅ All data types (numbers, text, booleans, lists, maps, nothing)
- ✅ Control flow (`if/otherwise`, `while`, `for each`, `repeat`)
- ✅ Functions with parameters and return values
- ✅ Full OOP (classes, inheritance, methods, properties)
- ✅ Error handling (`be careful when...if something fails`)
- ✅ String interpolation (`"Hello, {name}"`)
- ✅ Comments (`//` and `note:`)
- ✅ Modules and imports

### Standard Library
- 📝 **Text** — `upper`, `lower`, `trim`, `split`, `join`, `replace`, `find`, `contains`, `format`
- 📋 **Lists** — `add`, `sort`, `reverse`, `map`, `filter`, `find`, `flatten`, `unique`, `sum`, `range`
- 🗺️ **Maps** — `keys`, `values`, `has_key`, `merge`
- 🔢 **Math** — `abs`, `round`, `ceil`, `floor`, `sqrt`, `pow`, `sin`, `cos`, `tan`, `log`, `random`
- 📁 **Files** — `read_file`, `write_file`, `append_file`, `file_exists`, `list_files`, `delete_file`
- 🌐 **HTTP** — `http_get`, `http_post`, `http_put`, `http_delete`
- 📄 **JSON** — `json_parse`, `json_stringify`
- ⚙️ **System** — `run_command`, `current_time`, `sleep`, `get_environment`, `system_info`

### Developer Tools
- 🖥️ Interactive REPL with history
- 🛠️ CLI tool with `run`, `repl`, `check`, `new`, `version`
- ✅ File extension: `.dl`
- 📝 Beautiful error messages

## Syntax Reference

### Variables
```dialect
set name to "John"           // variable
the score is 100             // variable (alternate)
fix pi to 3.14159            // constant
set name to "Jane"           // reassign
```

### Data Types
```dialect
set num to 42                // number
set text to "hello"          // text
set flag to true             // boolean (true/false/yes/no)
set empty to nothing         // nothing (null)
set list to [1, 2, 3]        // list
set map to {"key": "value"}  // map
```

### Control Flow
```dialect
// If/Otherwise
if condition, then
    // ...
otherwise if other_condition
    // ...
otherwise
    // ...
done

// While
while condition
    // ...
done

// For Each
for each item in list
    // ...
done

// Repeat
repeat 5 times
    // ...
done
```

### Functions
```dialect
to greet(name) do
    say "Hello, " + name
done

to add(a, b) do
    give back a + b
done

set result to add(10, 20)
```

### Classes
```dialect
a Animal is defined as:
    has: name, sound
    to init(name, sound) do
        set this.name to name
        set this.sound to sound
    done
    to speak() do
        say this.name + " says " + this.sound
    done
done

a Dog inherits from Animal:
    to fetch() do
        say this.name + " fetches the ball!"
    done
done
```

### Error Handling
```dialect
be careful when:
    // risky code
if something fails as error:
    say "Error: " + error
done
```

### File I/O
```dialect
write "data" to "file.txt"
append "more" to "file.txt"
read from "file.txt" into content
```

### JSON
```dialect
set data to json_parse('{"name": "John"}')
say data["name"]
say json_stringify(data)
```

## Examples

Check the `examples/` directory:
- `hello.dl` — Hello World
- `conditions.dl` — Control flow
- `functions.dl` — Functions and recursion
- `collections.dl` — Lists, maps, and data
- `oop.dl` — Object-oriented programming
- `errors.dl` — Error handling
- `fileio.dl` — File operations
- `demo.dl` — Complete feature showcase

## File Extension

Dialect files use the `.dl` extension.

## License

MIT

---

*Dialect — Code that reads like English.* 🗣️
