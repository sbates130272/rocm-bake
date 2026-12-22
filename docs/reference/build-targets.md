# Build Targets And Tags

Every published repository is under
`snoc-strix.fold-leaffish.ts.net:8080/rocm-pytorch/`, elided below.

Each target emits **three** tags: a versioned one, `:latest`, and an
immutable `-g<sha>` tag whenever `VCS_REF` is non-empty. `pytorch-test`
is the exception, with one.

<!-- BEGIN BUILD_TARGETS -->

| Target | Repository | Versioned tag |
| --- | --- | --- |
| `rocm-runtime` | `rocm-runtime` | `${ROCM_VERSION}-${ARCH}` |
| `pytorch-src` | `pytorch-src` | `${PYTORCH_VERSION}` (no arch, no ROCm) |
| `pytorch-base` | `base` | `${ROCM_VERSION}-${PYTHON_VERSION}-${ARCH}` |
| `pytorch` | `pytorch` | `${PYTORCH_VERSION}-${ROCM_VERSION}-${ARCH}` |
| `pytorch-wheel` | `pytorch-wheel` | `${PYTORCH_VERSION}-${ROCM_VERSION}-${ARCH}` |
| `triton-wheel` | `triton-wheel` | `${TRITON_VERSION}-${ROCM_VERSION}` |
| `aiter-wheel` | `aiter-wheel` | `${PYTORCH_VERSION}-${ROCM_VERSION}-${ARCH}` |
| `torchvision-wheel` | `torchvision-wheel` | `${TORCHVISION_REF}-${ROCM_VERSION}-${ARCH}` |
| `atom-wheel` | `atom-wheel` | `${ATOM_REF}-${ROCM_VERSION}-${ARCH}` |
| `pytorch-run` | `runtime` | `${PYTORCH_VERSION}-${ROCM_VERSION}-${ARCH}` |
| `pytorch-test` | `pytorch` | `${PYTORCH_VERSION}-${ROCM_VERSION}-${ARCH}-test` |
| `cupy-wheel` | `cupy-wheel` | `${CUPY_REF}-${ROCM_VERSION}-${ARCH}` |
| `mori` | `mori` | `${MORI_REF}-${ROCM_VERSION}-${ARCH}` |
| `mori-wheel` | `mori-wheel` | `${MORI_REF}-${ROCM_VERSION}-${ARCH}` |
| `nixl-wheel` | `nixl-wheel` | `${NIXL_REF}-${ROCM_VERSION}-${ARCH}` |
| `vllm` | `vllm` | `${VLLM_REF}-${ROCM_VERSION}-${ARCH}` |
| `atom-vllm` | `atom-vllm` | `${VLLM_REF}-${ATOM_REF}-${ROCM_VERSION}-${ARCH}` |
| `vllm-emu-capture` | `vllm-emu-capture` | `${VLLM_REF}-${ROCM_VERSION}-${ARCH}` |
| `vllm-wheel` | `vllm-wheel` | `${VLLM_REF}-${ROCM_VERSION}-${ARCH}` |
| `vllm-emu` | `vllm-emu` | `${VLLM_REF}-emu` (no arch, no ROCm) |
| `vllm-emu-wheel` | `vllm-emu-wheel` | `${VLLM_REF}-emu` (no arch, no ROCm) |
| `lmcache` | `lmcache` | `${LMCACHE_REF}-${ROCM_VERSION}-${ARCH}` |
| `lmcache-wheel` | `lmcache-wheel` | `${LMCACHE_REF}-${ROCM_VERSION}-${ARCH}` |
| `lmcache-cpu` | `lmcache-cpu` | `${LMCACHE_REF}-cpu` (no arch, no ROCm) |
| `lmcache-cpu-wheel` | `lmcache-cpu-wheel` | `${LMCACHE_REF}-cpu` (no arch, no ROCm) |
| `vllm-cpu` | `vllm-cpu` | `${VLLM_REF}-cpu` (no arch, no ROCm) |
| `vllm-cpu-wheel` | `vllm-cpu-wheel` | `${VLLM_REF}-cpu` (no arch, no ROCm) |

<!-- END BUILD_TARGETS -->

`vllm-emu` and `vllm-emu-wheel` carry no `${ARCH}` because they contain no device code:
one wheel serves every card, from a profile pack rather than a GPU.
See [Emulated Serving](../architecture/emulation.md). The four `-cpu`
targets carry none because they are built for CPU on PyTorch's own CPU
torch, and form a bake group of their own, `cpu`, that is in no other
group; see [CPU Serving](../architecture/cpu.md). `pytorch-src` and
`triton-wheel` drop the arch for their own reasons — a source tree and
a compiler, respectively.

With the current defaults that resolves to:

<!-- BEGIN BUILD_TAGS -->

```text
rocm-runtime:10.2.0-full-gfx950
pytorch-src:2.16.0
base:10.2.0-full-3.14-gfx950
pytorch:2.16.0-10.2.0-full-gfx950
pytorch-wheel:2.16.0-10.2.0-full-gfx950
triton-wheel:3.9.0-10.2.0-full
aiter-wheel:2.16.0-10.2.0-full-gfx950
torchvision-wheel:v0.29.2-10.2.0-full-gfx950
atom-wheel:v0.1.12-10.2.0-full-gfx950
runtime:2.16.0-10.2.0-full-gfx950
pytorch:2.16.0-10.2.0-full-gfx950-test
cupy-wheel:v14.3.0-10.2.0-full-gfx950
mori:v1.2.5-10.2.0-full-gfx950
mori-wheel:v1.2.5-10.2.0-full-gfx950
nixl-wheel:v1.6.0-10.2.0-full-gfx950
vllm:v0.35.0-10.2.0-full-gfx950
atom-vllm:v0.35.0-v0.1.12-10.2.0-full-gfx950
vllm-emu-capture:v0.35.0-10.2.0-full-gfx950
vllm-wheel:v0.35.0-10.2.0-full-gfx950
vllm-emu:v0.35.0-emu
vllm-emu-wheel:v0.35.0-emu
lmcache:v0.5.9-10.2.0-full-gfx950
lmcache-wheel:v0.5.9-10.2.0-full-gfx950
lmcache-cpu:v0.5.9-cpu
lmcache-cpu-wheel:v0.5.9-cpu
vllm-cpu:v0.35.0-cpu
vllm-cpu-wheel:v0.35.0-cpu
```

<!-- END BUILD_TAGS -->

The table above and this list are generated from `rocm-bake.hcl` by
`make version-scrub`, as are the groups table, the Dockerfile table and
the lifecycle diagram below, and `make version-scrub-check` fails CI if
any of them drifts. `make zot-tags REPO=rocm-pytorch/pytorch` lists
what is actually published.

## Three Tags That Are Not What You Would Guess

**`triton-wheel` carries no architecture and is version-prefixed.**
Triton is a compiler and publishes one noarch wheel, so the tag is
`${TRITON_VERSION}-${ROCM_VERSION}` and stops there. `wheelhouse.py`
parses it without a gfx component.

**`pytorch-run` publishes to `runtime`, with the architecture.** It
compiles nothing and takes no `PYTORCH_ROCM_ARCH`, but it `COPY`s the
torch wheel out of `pytorch`, so what it ships is as
architecture-specific as that wheel. Without the architecture in the tag
a `gfx1201` runtime overwrote the `gfx950` one.

**`base` carries the architecture now, and did not used to.** It builds
FROM `rocm-runtime`, which holds kernel libraries for one card only, so
the apt and pip layers on top are architecture-independent while what is
underneath them is not. Without the architecture in the tag a `gfx950`
base would overwrite a `gfx1201` one exactly as `runtime` once did.

## Groups

<!-- BEGIN BUILD_GROUPS -->

| Group | Members |
| --- | --- |
| `default` | `rocm-runtime`, `pytorch-src`, `pytorch-base`, `pytorch`, `pytorch-wheel`, `triton-wheel`, `aiter-wheel`, `torchvision-wheel`, `atom-wheel`, `cupy-wheel`, `nixl-wheel`, `vllm`, `vllm-wheel`, `lmcache`, `lmcache-wheel`, `mori`, `mori-wheel` |
| `wheels` | `pytorch-wheel`, `triton-wheel`, `aiter-wheel`, `nixl-wheel`, `torchvision-wheel`, `atom-wheel`, `cupy-wheel`, `vllm-wheel`, `lmcache-wheel`, `mori-wheel` |
| `serving` | `torchvision-wheel`, `cupy-wheel`, `nixl-wheel`, `vllm`, `vllm-wheel`, `lmcache`, `lmcache-wheel`, `mori-wheel` |
| `emu` | `vllm-emu`, `vllm-emu-wheel` |
| `cpu` | `lmcache-cpu`, `lmcache-cpu-wheel`, `vllm-cpu`, `vllm-cpu-wheel` |

<!-- END BUILD_GROUPS -->

There is no `all` group. `pytorch-test`, `pytorch-run`, `atom-vllm` and
`vllm-emu-capture` are in no group at all —
[why](../architecture/build-graph.md#groups). `wheels` is separate
because each of its members builds `FROM` an image that must already be
published, so the group cannot run against a cold registry.
`WHEEL_REPOS` in the Makefile must match it; `check-defaults.py` fails
CI if it drifts.

## Dockerfiles

Every Dockerfile lives in `docker/`, and the build context is always the
repository root.

<!-- BEGIN BUILD_DOCKERFILES -->

| File | Produces |
| --- | --- |
| `Dockerfile.rocm-runtime` | `rocm-runtime` |
| `Dockerfile.pytorch-src` | `pytorch-src` |
| `Dockerfile.base` | `pytorch-base` |
| `Dockerfile.pytorch` | `pytorch`, `pytorch-wheel`, `pytorch-test` |
| `Dockerfile.triton` | `triton-wheel` |
| `Dockerfile.aiter` | `aiter-wheel` |
| `Dockerfile.torchvision` | `torchvision-wheel` |
| `Dockerfile.atom` | `atom-wheel` |
| `Dockerfile.runtime` | `pytorch-run` |
| `Dockerfile.cupy` | `cupy-wheel` |
| `Dockerfile.mori` | `mori`, `mori-wheel` |
| `Dockerfile.nixl` | `nixl-wheel` |
| `Dockerfile.vllm` | `vllm`, `vllm-wheel` |
| `Dockerfile.atom-vllm` | `atom-vllm` |
| `Dockerfile.vllm-emu-capture` | `vllm-emu-capture` |
| `Dockerfile.vllm-emu` | `vllm-emu`, `vllm-emu-wheel` |
| `Dockerfile.lmcache` | `lmcache`, `lmcache-wheel` |
| `Dockerfile.lmcache-cpu` | `lmcache-cpu`, `lmcache-cpu-wheel` |
| `Dockerfile.vllm-cpu` | `vllm-cpu`, `vllm-cpu-wheel` |

<!-- END BUILD_DOCKERFILES -->

A wheel target is the same Dockerfile built to its `wheel` stage, which
is why each `*-wheel` inherits from its image target.

## Image Lifecycle

<!-- BEGIN BUILD_LIFECYCLE -->

```mermaid
flowchart LR
    upstream["rocm/dev-ubuntu-26.04:10.2.0-full"]
    rocm_runtime["<b>rocm-runtime</b><br/>pruned to one arch<br/>one layer"]
    base["<b>base</b><br/>+ Python 3.14<br/>+ dev tools<br/>+ sccache client"]
    pytorch["<b>pytorch</b><br/>built from source<br/>+ HIP/ROCm<br/>+ our triton wheel"]
    runtime["<b>runtime</b><br/>torch wheel installed<br/>no build tools"]
    upstream --> rocm_runtime
    rocm_runtime --> base
    base --> pytorch
    pytorch --> runtime
```

<!-- END BUILD_LIFECYCLE -->

The arrows are build order. `runtime` is the one place that differs from
layering: it is built `FROM` `rocm-runtime` and copies site-packages out
of `pytorch`, which is why it has no build tools.

## Cache Repositories

Each target exports its layers to a `*-cache` repository, listed in
[Caching](../architecture/caching.md#2-the-layer-cache-in-zot). `make
clean-cache` removes all of them, locally; the registry must be
pruned separately.
