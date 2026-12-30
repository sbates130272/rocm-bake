# Warm parallel wheel build — 20261230T175251Z

- **started** Wed 30 Dec 2026 11:52:51 CST
- **arch** `gfx1201` · **commit** `41ec28d`
- **wall clock** 16m13s · **exit** 0
- **sample interval** 5s · **sccache prefix** ``

> Throughput, not isolated per-target cost: the builds ran concurrently and shared the sccache store and registry, both on Strix, which is also a build node. For clean per-wheel numbers use `bench.sh cold`, which serialises on purpose.

## CPU busy by builder

![CPU busy by builder](cpu.svg)

## Network receive by builder

![Network receive by builder](net.svg)

## Build steps by builder

![Build steps by builder](timeline.svg)

## Interactive chart

![Interactive chart](index.html)

## Cache bytes written (cumulative)

![Cache bytes written (cumulative)](writes.svg)

## Per-builder totals

| builder | peak CPU | mean CPU | min free mem | net received |
|---|---|---|---|---|
| snoc-strix | 78% | 13% | 54.3GB | 11.2GB |
| snoc-think | 99% | 7% | 112.9GB | 3.5GB |

## Per-target build steps

| target | node | start | build | total | prev total | change | cached |
|---|---|---|---|---|---|---|---|
| triton-wheel | snoc-strix | 00:00:07 | 0s | 6s | 7m47s | -99% | 13/26 |
| mori-wheel | snoc-think | 00:00:07 | 1m16s | 1m30s | 1m30s | -0% | 2/27 |
| pytorch-wheel | snoc-strix | 00:00:19 | 2m21s | 3m38s | 5m28s | -34% | 4/34 |
| cupy-wheel | snoc-think | 00:01:47 | 4m58s | 5m16s | 24s | +1195% | 2/27 |
| pytorch | snoc-strix | 00:03:58 | 23s | 33s | 51s | -36% | 2/22 |
| nixl-wheel | snoc-strix | 00:04:41 | 1m20s | 1m31s | 1m49s | -17% | 1/33 |
| atom-wheel | snoc-strix | 00:06:13 | 5m19s | 6m04s | 5m54s | +3% | 3/33 |
| aiter-wheel | snoc-think | 00:07:04 | 1m08s | 2m13s | 1m38s | +36% | 2/31 |
| lmcache-wheel | snoc-think | 00:09:18 | 1m20s | 1m40s | 1m34s | +7% | 3/35 |
| torchvision-wheel | snoc-think | 00:11:00 | 20s | 36s | 31s | +16% | 2/27 |
| vllm-wheel | snoc-think | 00:11:42 | 3m04s | 4m30s | 3m46s | +19% | 4/41 |

*start* is elapsed from the beginning of this run, so it compares across runs. *build* is the span of the target's own steps; *total* is what the builder reported for it. The gap between them is setup plus cache export — which is why `change` is computed on *total*. A `*` marks a target whose previous run predates that measurement, so its comparison is build-vs-build and excludes the export on both sides.
*previous* is `20261230T172452Z`.

*buildkit transfer* is what BuildKit itself moved — context, layer pulls and exports. Downloads made **inside** a RUN step (apt, pip, git) are invisible to it and show up only in the node's network series above, which is why the two disagree.

## Cache writes

| stream | objects | bytes | first | last |
|---|---|---|---|---|
| sccache (compiler) | 15 | 6.4MB | +1m04s | +14m14s |
| Zot blobs (layer cache) | 0 | - | - | - |

## Published artifacts

```
  pytorch-wheel  384.3 MB  (32 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-30 11:24  gfx1201   device-gfx1201   2.16.0    10.2.0-full    384.3 MB  -                torch-2.16.0a0+git27e20e8.rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 30 older tag(s); ZOT_TAGS=0 for all
      latest
  triton-wheel  431.4 MB  (18 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-30 11:24  noarch    -                3.9.0     10.2.0-full    431.4 MB  -                triton-3.9.0+gitb7ddcf86.rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 16 older tag(s); ZOT_TAGS=0 for all
      latest
  aiter-wheel  157.0 MB  (32 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-30 11:24  gfx1201   device-gfx1201   2.16.0    10.2.0-full    157.0 MB  -                amd_aiter-0.1.34+rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 30 older tag(s); ZOT_TAGS=0 for all
      latest
  nixl-wheel  14.2 MB  (31 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-30 11:24  gfx1201   device-gfx1201   v1.6.0    10.2.0-full     14.2 MB  -                nixl-1.6.0+rocm10.2.0-py3-none-any.whl
      … 29 older tag(s); ZOT_TAGS=0 for all
      latest
  torchvision-wheel  1.6 MB  (25 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-30 11:24  gfx1201   device-gfx1201   v0.29.2   10.2.0-full      1.6 MB  -                torchvision-0.29.2+rocm10.2.0-py3-none-manylinux_2_39_x86_64.whl
      … 23 older tag(s); ZOT_TAGS=0 for all
      latest
  atom-wheel  49.3 MB  (41 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-30 11:24  gfx1201   device-gfx1201   v0.1.13   10.2.0-full     49.3 MB  -                atom-0.1.13+rocm10.2.0-cp314-none-manylinux_2_38_x86_64.whl
      … 39 older tag(s); ZOT_TAGS=0 for all
      latest
  cupy-wheel  46.5 MB  (30 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-30 11:24  gfx1201   device-gfx1201   v14.3.0   10.2.0-full     46.5 MB  -                cupy-14.3.0+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 28 older tag(s); ZOT_TAGS=0 for all
      latest
  vllm-wheel  78.7 MB  (43 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-30 11:24  gfx1201   device-gfx1201   v0.36.0   10.2.0-full     78.7 MB  -                vllm-0.36.0+rocm102-cp314-cp314-linux_x86_64.whl
      … 41 older tag(s); ZOT_TAGS=0 for all
      latest
  lmcache-wheel  10.3 MB  (45 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-30 11:24  gfx1201   device-gfx1201   v0.6.0    10.2.0-full     10.3 MB  -                lmcache-0.6.0+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 43 older tag(s); ZOT_TAGS=0 for all
      latest
  mori-wheel  17.2 MB  (27 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-30 11:24  gfx1201   device-gfx1201   v1.2.6    10.2.0-full     17.2 MB  -                amd_mori-1.2.6+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 25 older tag(s); ZOT_TAGS=0 for all
      latest
```

