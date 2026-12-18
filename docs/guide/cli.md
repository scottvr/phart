# Using the CLI

phart also comes as a handy **CLI tool**, set up for you when you `pip install` phart.
The phart **CLI** can read graphs in **graphml** or **dot** format. Additionally, the phart CLI
can read _python code_ that itself makes use of phart such as that above, so that it can be tested from the command-line, allowing you to try out various display options without having to edit your code repeatedly to see what works best.

phart supports ASCII and Unicode, and will try to use the sensible default for your
terminal environment.

Every option is listed in the [CLI reference](../reference/cli.md); [api-options.md](../api-options.md) gives the Python equivalent of each.

## Output options

phart has lots of output options. Here's a good use for the **cli** as I described above.
We can test other options, without having to edit that python script we just wrote.

Let's see how the balanced tree looks with the nodes in bounding boxes:

<!-- sample-output: phart examples/balanced_tree.py --bboxes --hpad 2 --style minimal --layer-spacing 3 --ascii -->

```bash
$ phart balanced_tree.py --bboxes --hpad 2 --style minimal --layer-spacing 3  --ascii
                +-----+
                |  0  |
                +-----+
        +----------+----------+
        v                     v
     +-----+               +-----+
     |  1  |               |  2  |
     +-----+               +-----+
   +----+-----+          +----+-----+
   v          v          v          v
+-----+    +-----+    +-----+    +-----+
|  3  |    |  4  |    |  5  |    |  6  |
+-----+    +-----+    +-----+    +-----+
```

We can increase the space between "layers" of nodes, we can move the edges to connect to/from "ports" on the most efficient side of the nodes, and we can render in unicode, using the same script, by passing the options via the command-line until we find what we like:

<!-- sample-output: phart examples/balanced_tree.py --bboxes --hpad 2 --style minimal --layer-spacing 4 --edge-anchors ports -->

```
$ phart balanced_tree.py --bboxes --hpad 2 --style minimal --layer-spacing 4 --edge-anchors ports
                ┌─────┐
                │  0  │
                └─────┘
         ┌───────┘   └───────┐
         │                   │
         v                   v
     ┌─────┐               ┌─────┐
     │  1  │               │  2  │
     └─────┘               └─────┘
    ┌─┘   └──┐            ┌─┘   └──┐
    │        │            │        │
    v        v            v        v
┌─────┐    ┌─────┐    ┌─────┐    ┌─────┐
│  3  │    │  4  │    │  5  │    │  6  │
└─────┘    └─────┘    └─────┘    └─────┘
```

We can put a NodeStyle around our label, and put a bounding box around that, and have all
edges come out of the center of the boxes.

<!-- sample-output: phart examples/balanced_tree.py --bboxes --hpad 0 --style round --layer-spacing 4 --edge-anchors center -->

```
$ phart balanced_tree.py --bboxes --hpad 0 --style round --layer-spacing 4 --edge-anchors center
             ┌───┐
             │(0)│
             └───┘
      ┌────────┤
      │        └────────┐
      v                 v
    ┌───┐             ┌───┐
    │(1)│             │(2)│
    └───┘             └───┘
  ┌───┤             ┌───┤
  │   └────┐        │   └────┐
  v        v        v        v
┌───┐    ┌───┐    ┌───┐    ┌───┐
│(3)│    │(4)│    │(5)│    │(6)│
└───┘    └───┘    └───┘    └───┘
```

Let's look a slightly more interesting graph, courtesy of a user in the [Discussions](https://github.com/scottvr/phart/discussions/15).

His script generates a Collatz Tree, and takes an argument for the depth for which you wish to calculate terms. As you will see, we can pass arguments for the **phart cli** to use as
arguments for the script you've given it as an input file. We will just separate the
switches meant for phart from any switches meant for the script it is loading by an extra
`--`, like so:

`phart --charset unicode --style minimal  --hpad 1 --binary-tree
  --node-spacing 1 --layer-spacing 4  --vpad 0  --edge-anchors ports --bboxes
  examples/collatz.py -- 1 `

This results in the following graph:

<!-- sample-output: phart --charset unicode --style minimal --hpad 1 --binary-tree --node-spacing 1 --layer-spacing 4 --vpad 0 --edge-anchors ports --bboxes examples/collatz.py -- 1 -->

```
depth: 1
max_depth: 1
max_val 2
         ┌───┐
         │ 1 │
         └───┘
        ┌─┘ └─┐
        │     │
        v     v
     ┌───┐  ┌────┐
     │ 2 │  │ Z1 │
     └───┘  └────┘
    ┌─┘ └─┐
    │     │
    v     v
┌────┐  ┌────┐
│ L1 │  │ L2 │
└────┘  └────┘
```

You can see that all of the number terms are on the left, while Leaves, Zero, Fractals,
etc are to the right (and also the terminal Leaves at the bottom of the tree.)

Now that phart has ANSI color support, we can also use the same 'side' edge attribute
that enables the left/right sorting to apply color to the paths representing edges in
the output. (And, because it is simply console text, you can pipe it elsewhere, redirect it, and so on.
As we'll see here, I will `tail` to just the last 15 lines of output so I can just see
something new and interesting, further down the tree:

```bash
$ phart --colors attr --edge-color-rule side:left=green,right=red --bboxes \
 --charset unicode --no-color-nodes examples/collatz.py -- 5 | tail -15
```

This gives us the following output, which I'll share via screenshot, because GitHub is picky about letting one color a markdown document:

<img width="325" height="218" alt="collatz-5-tail-15" src="https://github.com/user-attachments/assets/bcd4cd1b-322a-464a-b1b6-e0e1359332a0" />

There are more examples scripts in the repo, along with a README in the examples/ directory

## Python Files

While developing and testing some new functionality, I had some demo scripts that themselves contained functions for spitting out various graphs and I wanted to test just a specific graph's function from a given file, so this feature was added; likely no one else will ever need this functionality.

PHART can directly execute Python files that create and render graphs. When given a Python file, PHART will:

1. First try to execute the specified function (if `--function` is provided)
2. Otherwise, try to execute a `main()` function if one exists
3. Finally, execute code in the `if __name__ == "__main__":` block

You can execute the phart python file in a couple of ways:

```bash
# Execute main() or __main__ block (default behavior)
phart graph.py

# Execute a specific function
phart graph.py --function demonstrate_graph

# Use specific rendering options (as already shown)
phart graph.py --charset ascii --style round
```

### Option handling when passed a .py file

- Command-line options will override general settings (like --charset or --style)
- Custom settings (like custom_decorators) are ~~never~~mostly never overridden by command-line defaults. Sometimes you can even combine multiple conflicting style options
  to interesting effect. (I will get around to fixing those things.)

This means you can set specific options in your code while still using command-line
options to adjust general rendering settings.
