# Installation

Requires Python >= 3.10 and NetworkX >= 3.3.

From PyPI:

```bash
pip install phart
```

From source (latest `main`):

```bash
git clone https://github.com/scottvr/phart
cd phart
python3 -m venv .venv
. .venv/bin/activate
# or .venv\Scripts\activate on Windows
pip install .
```

Optional dependency groups are available by category:

- Examples/DOT support: `pip install -e '.[examples]'`
- SVG support: `pip install -e '.[svg]'`
- Extra bundle: `pip install -e '.[extra]'`
- Everything: `pip install -e '.[all]'`

If installing from PyPI instead of source, use `pip install 'phart[all]'` (or any specific extra group).

Nix users: [nixpkgs](https://github.com/NixOS/nixpkgs/tree/master/pkgs/development/python-modules/phart) packages phart too; its version may lag behind PyPI.

## DOT files need pydot

Reading `.dot` / `.gv` files uses pydot, which comes with the `examples` group (`pip install 'phart[examples]'`). The `extra` group below includes it too, along with pygraphviz, which needs Graphviz installed to build:

```bash
pip install phart[extra]
```

or using requirements file

```bash
pip install -r requirements/extra.txt
```

## Running from a source checkout

When working directly from a source checkout, you can bypass any installed
console-script shim and run the CLI module directly:

```bash
PYTHONPATH=src python -m phart --version
```
