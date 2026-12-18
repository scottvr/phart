#!/usr/bin/env python3
"""A microcontroller wiring harness drawn as a block diagram.

phart lays a directed graph out in layers, which suits a harness: the MCU at
the top, each bus below it, the devices on each bus below that. Pin numbers
go inside the boxes as multi-line labels, and colours follow the net.

From an ESP32-S3 build with three nRF24 radios, an OLED, five buttons and a
NeoPixel.

    python examples/wiring_topology.py              # Unicode text
    python examples/wiring_topology.py --ascii      # 7-bit ASCII
    python examples/wiring_topology.py --svg > wiring.svg
    python examples/wiring_topology.py --color      # ANSI colours

or through phart's CLI, which turns the coloured text into any output format:

    phart examples/wiring_topology.py --output-format svg -- --color
"""

import argparse
import sys

import networkx as nx

from phart import ASCIIRenderer, LayoutOptions, NodeStyle

MCU = "ESP32-S3 N16R8"
SPI = "SPI bus\nSCK12 MOSI11 MISO13"
I2C = "I2C\nSDA8 SCL9"
BTN = "Buttons ->GND\nUp42 Dn41 OK40\nBk39 Sel47"
NEO = "NeoPixel\nGPIO48"

# net -> colour
COLOR = {
    "mcu": "#8ab4ff",
    "spi": "#ef8a17",
    "i2c": "#17b3b3",
    "btn": "#36c25a",
    "neo": "#d84fbf",
    "radio": "#9a7bff",
    "oled": "#17b3b3",
}

LEGEND = (
    "\nPower rails: 3V3 -> OLED VCC;  5V rail -> all nRF24 VCC (via YL-105 adapters)\n"
    "and into ESP32 5VIN;  GND -> OLED GND + all nRF24 GND + button commons.\n"
    "nRF24 on YL-105 adapters: feed the adapter VCC 5V, NOT 3V3 -- its AMS1117\n"
    "regulator needs the headroom and carries the decoupling cap on board.\n"
    "nRF24 signal pins (CE/CSN/SCK/MOSI/MISO) stay 3.3V -- direct to GPIO.\n"
    "Buttons are INPUT_PULLUP, active-low.\n"
)


def build() -> nx.DiGraph:
    g = nx.DiGraph()
    g.add_edge(MCU, SPI)
    g.add_edge(MCU, I2C)
    g.add_edge(MCU, BTN)
    g.add_edge(MCU, NEO)
    g.add_edge(SPI, "nRF24 #1 YL-105\nCE5 CSN17 VCC=5V")
    g.add_edge(SPI, "nRF24 #2 YL-105\nCE16 CSN4 VCC=5V")
    g.add_edge(SPI, "nRF24 #3 YL-105\nCE15 CSN2 VCC=5V")
    g.add_edge(I2C, "OLED\n128x64")
    role = {MCU: "mcu", SPI: "spi", I2C: "i2c", BTN: "btn", NEO: "neo"}
    for n in g.nodes():
        if n in role:
            g.nodes[n]["role"] = role[n]
        elif n.startswith("nRF24"):
            g.nodes[n]["role"] = "radio"
        else:
            g.nodes[n]["role"] = "oled"
    return g


def options(use_ascii: bool, colored: bool, arrows: str = "ascii") -> LayoutOptions:
    rules = (
        [
            {"target": "node", "when": f'node.role == "{k}"', "set": {"color": v}}
            for k, v in COLOR.items()
        ]
        if colored
        else []
    )
    return LayoutOptions(
        node_style=NodeStyle.BBOX,
        bbox_multiline_labels=True,
        node_spacing=4,
        layer_spacing=2,
        use_ascii=use_ascii,
        ansi_colors=colored,
        color_nodes=colored,
        edge_color_mode="source",
        style_rules=rules,
        edge_arrow_style=arrows,
    )


def render_text(use_ascii: bool, colored: bool = False) -> str:
    renderer = ASCIIRenderer(build(), options=options(use_ascii, colored=colored))
    return renderer.render() + "\n" + LEGEND


def render_svg() -> str:
    # An SVG never reaches a terminal, so it can use Unicode arrowheads. Path
    # mode draws each glyph's outline (DejaVu Sans Mono by default), so the
    # picture looks the same in every viewer. Needs phart[svg].
    renderer = ASCIIRenderer(
        build(), options=options(use_ascii=False, colored=True, arrows="unicode")
    )
    return renderer.render_svg(
        text_mode="path", cell_px=14, bg_color="#0e1117", fg_color="#cdd3de"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--ascii", action="store_true", help="7-bit ASCII text")
    parser.add_argument("--color", action="store_true", help="ANSI colours")
    parser.add_argument("--svg", action="store_true", help="SVG instead of text")
    args = parser.parse_args()
    text = render_svg() if args.svg else render_text(args.ascii, args.color)
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
