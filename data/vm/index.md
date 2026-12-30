# VM runs

The published wheels, installed with pip into a QEMU guest and serving a model on an emulated GPU.

> The GPU is emulated. These times are the emulator's on a four-core runner, not a card's, and are comparable only with each other.

| run | build | runner | Install | vLLM alone | LMCache MP, L1 | NIXL L2, NVMe | NIXL L2, NVMe-oF |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [20261227T131436Z](20261227T131436Z/) | `10.2.0.20261227+gfx1250.dfd2a97d` | EPYC 9V74 | pass · 136.0s | pass · up 250.7s, 0.10 tok/s | pass · up 200.9s, 25.9s → 11.0s | pass · up 198.0s, 27.2s → 15.4s | pass · up 196.1s, 26.2s → 10.9s |
| [20261223T011116Z](20261223T011116Z/) | `10.2.0.20261222+gfx1250.dfd2a97d` | Xeon 6975P-C | pass · 110.7s | pass · up 230.6s, 0.12 tok/s | pass · up 190.8s, 23.4s → 8.80s | pass · up 187.3s, 23.9s → 9.00s | pass · up 186.3s, 24.7s → 12.3s |
