"""
Dialect Package Manager (dpm) — Install, manage, and publish Dialect packages 📦
"""

import os
import json
import shutil
import hashlib
import urllib.request
import urllib.error

DIALECT_HOME = os.path.expanduser("~/.dialect")
PACKAGES_DIR = os.path.join(DIALECT_HOME, "packages")
REGISTRY_URL = "https://registry.dialect-lang.org"
INDEX_FILE = os.path.join(DIALECT_HOME, "index.json")
CONFIG_FILE = os.path.join(DIALECT_HOME, "config.json")


def ensure_dirs():
    """Ensure all required directories exist."""
    os.makedirs(PACKAGES_DIR, exist_ok=True)
    if not os.path.exists(CONFIG_FILE):
        _save_config_raw({"name": "", "version": "1.0.0", "packages": {}})


def _save_config_raw(config):
    """Save config without ensure_dirs check (internal use)."""
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f, indent=2)


def load_config():
    """Load package configuration."""
    ensure_dirs()
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'r') as f:
            return json.load(f)
    return {"name": "", "version": "1.0.0", "packages": {}}


def save_config(config):
    """Save package configuration."""
    os.makedirs(PACKAGES_DIR, exist_ok=True)
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f, indent=2)


def init_project(name=None):
    """Initialize a new Dialect project."""
    if name is None:
        name = os.path.basename(os.getcwd())

    config = {
        "name": name,
        "version": "1.0.0",
        "description": "",
        "author": "",
        "license": "MIT",
        "main": "main.dl",
        "packages": {},
        "dev_packages": {},
        "scripts": {
            "start": f"dialect {name}/main.dl",
            "test": f"dialect test.dl",
            "check": f"dialect check main.dl"
        }
    }

    with open("dialect.json", 'w') as f:
        json.dump(config, f, indent=2)

    # Create directory structure
    os.makedirs(name, exist_ok=True)
    os.makedirs("tests", exist_ok=True)
    os.makedirs("public", exist_ok=True)

    # Create main file
    main_file = os.path.join(name, "main.dl")
    if not os.path.exists(main_file):
        with open(main_file, 'w') as f:
            f.write(f'''// {name} - A Dialect Project
// Built with Dialect 🗣️

say "🗣️ Welcome to {name}!"
say "Starting application..."

// Your code here
set version to "1.0.0"
say "Version: " + version
''')

    # Create test file
    test_file = "tests/test_main.dl"
    if not os.path.exists(test_file):
        with open(test_file, 'w') as f:
            f.write(f'''// Tests for {name}

say "Running tests..."

// Add your tests here
say "All tests passed! ✅"
''')

    # Create README
    readme = "README.md"
    if not os.path.exists(readme):
        with open(readme, 'w') as f:
            f.write(f'''# {name}

A project built with [Dialect](https://github.com/dialect-lang/dialect) 🗣️

## Getting Started

```bash
# Run the project
dialect {name}/main.dl

# Run tests
dialect tests/test_main.dl
```

## Project Structure

```
{name}/
├── main.dl          # Main entry point
├── dialect.json     # Package configuration
├── tests/           # Test files
├── public/          # Static files (web projects)
└── README.md        # This file
```

## License

MIT
''')

    print(f"  ✅ Initialized project '{name}'")
    print(f"  📁 Project structure:")
    print(f"    dialect.json     (package config)")
    print(f"    {name}/main.dl   (entry point)")
    print(f"    tests/           (test directory)")
    print(f"    public/          (static files)")
    print(f"    README.md        (documentation)")
    print(f"\n  Run with: dialect {name}/main.dl")
    return True


def install_package(name, version="latest"):
    """Install a Dialect package."""
    ensure_dirs()
    config = load_config()

    print(f"  📦 Installing {name}...")

    # Check if it's a local/folder package
    local_path = os.path.join(PACKAGES_DIR, name)
    if os.path.exists(local_path):
        print(f"  ✅ {name} is already installed")
        return True

    # Try to download from registry (simulated for now)
    # In production, this would hit the real registry
    pkg_dir = os.path.join(PACKAGES_DIR, name)
    os.makedirs(pkg_dir, exist_ok=True)

    # Create a placeholder package
    pkg_info = {
        "name": name,
        "version": version if version != "latest" else "1.0.0",
        "description": f"Dialect package: {name}",
        "main": "index.dl"
    }

    with open(os.path.join(pkg_dir, "package.json"), 'w') as f:
        json.dump(pkg_info, f, indent=2)

    # Create index.dl
    with open(os.path.join(pkg_dir, "index.dl"), 'w') as f:
        f.write(f'// Package: {name}\nsay "Package {name} loaded"\n')

    # Update config
    config["packages"][name] = version
    save_config(config)

    print(f"  ✅ Installed {name}@{version}")
    return True


def uninstall_package(name):
    """Uninstall a Dialect package."""
    ensure_dirs()
    config = load_config()

    pkg_dir = os.path.join(PACKAGES_DIR, name)
    if os.path.exists(pkg_dir):
        shutil.rmtree(pkg_dir)
        if name in config.get("packages", {}):
            del config["packages"][name]
        save_config(config)
        print(f"  ✅ Uninstalled {name}")
        return True
    else:
        print(f"  ❌ Package {name} is not installed")
        return False


def list_packages():
    """List all installed packages."""
    ensure_dirs()
    config = load_config()

    packages = config.get("packages", {})
    if not packages:
        print("  No packages installed")
        return

    print(f"  📦 Installed packages ({len(packages)}):")
    for name, version in packages.items():
        print(f"    {name}@{version}")


def search_packages(query):
    """Search for packages (simulated registry)."""
    # In production, this would query the real registry
    print(f"  🔍 Searching for '{query}'...")
    print(f"  (Registry search not yet available)")
    print(f"  Use: dpm install <package-name>")


def create_package(name):
    """Create a new package template."""
    pkg_dir = name
    os.makedirs(pkg_dir, exist_ok=True)

    pkg_info = {
        "name": name,
        "version": "1.0.0",
        "description": "",
        "author": "",
        "license": "MIT",
        "main": "index.dl",
        "keywords": [],
        "repository": ""
    }

    with open(os.path.join(pkg_dir, "package.json"), 'w') as f:
        json.dump(pkg_info, f, indent=2)

    with open(os.path.join(pkg_dir, "index.dl"), 'w') as f:
        f.write(f'''// Package: {name}
// Dialect package

// Export your functions and classes here
to hello() do
    say "Hello from {name}!"
done
''')

    with open(os.path.join(pkg_dir, "README.md"), 'w') as f:
        f.write(f"# {name}\n\nA Dialect package.\n")

    with open(os.path.join(pkg_dir, "LICENSE"), 'w') as f:
        f.write("MIT License\n")

    print(f"  ✅ Created package '{name}'")
    print(f"  📁 {name}/")
    print(f"    package.json")
    print(f"    index.dl")
    print(f"    README.md")
    print(f"    LICENSE")


def run_script(script_name):
    """Run a script defined in dialect.json."""
    if not os.path.exists("dialect.json"):
        print("  ❌ No dialect.json found. Run 'dialect init' first.")
        return False

    with open("dialect.json", 'r') as f:
        config = json.load(f)

    scripts = config.get("scripts", {})
    if script_name not in scripts:
        print(f"  ❌ Script '{script_name}' not found")
        print(f"  Available scripts: {', '.join(scripts.keys())}")
        return False

    cmd = scripts[script_name]
    print(f"  🏃 Running: {cmd}")
    os.system(cmd)
    return True


def publish_package():
    """Publish a package to the registry."""
    if not os.path.exists("package.json"):
        print("  ❌ No package.json found. Run 'dialect create <name>' first.")
        return False

    with open("package.json", 'r') as f:
        pkg = json.load(f)

    print(f"  📤 Publishing {pkg['name']}@{pkg['version']}...")
    print(f"  (Registry publishing not yet available)")
    print(f"  Package ready for publishing!")
    return True


# CLI interface
def dpm_main(args):
    """Main entry point for the package manager."""
    if not args:
        print_usage()
        return

    command = args[0]

    if command == "init":
        name = args[1] if len(args) > 1 else None
        init_project(name)
    elif command == "install" or command == "i":
        if len(args) < 2:
            # Install all from dialect.json
            if os.path.exists("dialect.json"):
                with open("dialect.json", 'r') as f:
                    config = json.load(f)
                for pkg, ver in config.get("packages", {}).items():
                    install_package(pkg, ver)
            else:
                print("  ❌ Usage: dialect install <package>")
        else:
            name = args[1]
            version = args[2] if len(args) > 2 else "latest"
            install_package(name, version)
    elif command == "uninstall" or command == "remove" or command == "rm":
        if len(args) < 2:
            print("  ❌ Usage: dialect uninstall <package>")
        else:
            uninstall_package(args[1])
    elif command == "list" or command == "ls":
        list_packages()
    elif command == "search":
        if len(args) < 2:
            print("  ❌ Usage: dialect search <query>")
        else:
            search_packages(args[1])
    elif command == "create":
        if len(args) < 2:
            print("  ❌ Usage: dialect create <package-name>")
        else:
            create_package(args[1])
    elif command == "run":
        if len(args) < 2:
            print("  ❌ Usage: dialect run <script>")
        else:
            run_script(args[1])
    elif command == "publish":
        publish_package()
    elif command == "test":
        run_script("test")
    elif command == "build":
        run_script("build")
    else:
        print(f"  ❌ Unknown command: {command}")
        print_usage()


def print_usage():
    print("""
  📦 Dialect Package Manager (dpm)

  Usage:
    dialect init [name]          Initialize a new project
    dialect install <pkg>        Install a package
    dialect uninstall <pkg>      Uninstall a package
    dialect list                 List installed packages
    dialect search <query>       Search for packages
    dialect create <name>        Create a new package
    dialect run <script>         Run a script from dialect.json
    dialect test                 Run tests
    dialect build                Build the project
    dialect publish              Publish a package

  Examples:
    dialect init myapp
    dialect install web
    dialect install database
    dialect run start
    dialect test
""")
