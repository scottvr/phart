# Layout and routing

## Layout strategies

See [LAYOUT-STRATEGIES.md](../LAYOUT-STRATEGIES.md) in the repo for some examples of output.
I have also documented one of the scripts in the `examples/` directory and shown its output here in [TRIADIC-CENSUS.md](https://github.com/scottvr/phart/blob/main/examples/docs/TRIADIC-CENSUS.md)

## Node ordering

```
  --node-order {layout-default,preserve,alpha,natural,numeric}
                        Node ordering policy: layout-default (default), preserve, alpha, natural, or numeric
  --node-order-attr NODE_ORDER_ATTR
                        Optional node attribute name to use as the ordering key
  --node-order-reverse
                        The result of the sorting method used by the layout strategy will be reversed
```

### Intended usage examples:

- `--node-order natural`
- `--node-order-attr label --node-order alpha`
- `--node-order-attr rank --node-order numeric`
- `--node-order alpha --node-order-reverse`

## Ports and two-way edges

```
  --shared-ports {any,minimize,none}
                        Terminal port sharing policy: any (default), minimize (prefer unused points on the same face),
                        or none (avoid sharing until the node has no free terminal slots)
  --bidirectional-mode {coalesce,separate}
                        How to render reciprocal directed edges: coalesce (default) draws one shared route with arrows
                        at both ends; separate draws each direction independently
```

Regarding `shared_ports_mode`, which was added to LayoutOptions in styles.py and exposed in the cli as `--shared-ports {any,minimize,none}`:

- `any`: legacy compact behavior. Reuse within the local face pool is allowed once that local pool is exhausted. This is the default.
- `minimize`: avoid reuse on the same face by expanding to the rest of that face before sharing a terminal slot.
- `none`: do the minimize behavior, and also rebalance endpoints across other node faces so sharing is avoided until the node has no free terminal slots left anywhere.
