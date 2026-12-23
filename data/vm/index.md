# VM runs

The published wheels, installed with pip into a QEMU guest and serving a model on an emulated GPU.

> The GPU is emulated. These times are the emulator's on a four-core runner, not a card's, and are comparable only with each other.

| run | build | runner | Install | vLLM alone | LMCache MP, L1 | NIXL L2, NVMe | NIXL L2, NVMe-oF |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [20261223T011116Z](20261223T011116Z/) | `10.2.0.20261222+gfx1250.dfd2a97d` | Xeon 6975P-C | pass · 110.7s | pass · up 230.6s, 0.12 tok/s | pass · up 190.8s, 23.4s → 8.80s | pass · up 187.3s, 23.9s → 9.00s | pass · up 186.3s, 24.7s → 12.3s |
