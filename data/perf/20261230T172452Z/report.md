# Warm parallel wheel build — 20261230T172452Z

- **started** Wed 30 Dec 2026 11:24:52 CST
- **arch** `gfx950` · **commit** `41ec28d`
- **wall clock** 23m42s · **exit** 0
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
| snoc-strix | 100% | 15% | 23.9GB | 7.6GB |
| snoc-think | 55% | 2% | 85.4GB | 2.3GB |

## Per-target build steps

| target | node | start | build | total | prev total | change | cached |
|---|---|---|---|---|---|---|---|
| triton-wheel | snoc-strix | 00:00:02 | 2m25s | 7m47s | 5m10s | +50% | 2/26 |
| mori-wheel | snoc-think | 00:00:03 | 1m17s | 1m30s | 2m07s | -29% | 2/27 |
| cupy-wheel | snoc-think | 00:01:34 | 13s | 24s | 7s | +210% | 10/27 |
| pytorch-wheel | snoc-strix | 00:07:50 | 4m03s | 5m28s | 3m27s | +59% | 4/34 |
| pytorch | snoc-think | 00:13:20 | 27s | 51s | 33s | +53% | 2/22 |
| nixl-wheel | snoc-strix | 00:14:13 | 1m38s | 1m49s | 1m31s | +20% | 1/33 |
| atom-wheel | snoc-think | 00:14:13 | 4m46s | 5m54s | 6m52s | -14% | 2/33 |
| aiter-wheel | snoc-strix | 00:16:03 | 55s | 1m38s | 1m33s | +5% | 3/31 |
| lmcache-wheel | snoc-strix | 00:17:42 | 1m23s | 1m34s | 1m40s | -7% | 3/35 |
| torchvision-wheel | snoc-strix | 00:19:17 | 20s | 31s | 31s | +1% | 2/27 |
| vllm-wheel | snoc-strix | 00:19:55 | 2m54s | 3m46s | 9m04s | -58% | 4/41 |

*start* is elapsed from the beginning of this run, so it compares across runs. *build* is the span of the target's own steps; *total* is what the builder reported for it. The gap between them is setup plus cache export — which is why `change` is computed on *total*. A `*` marks a target whose previous run predates that measurement, so its comparison is build-vs-build and excludes the export on both sides.
*previous* is `20261230T154911Z`.

*buildkit transfer* is what BuildKit itself moved — context, layer pulls and exports. Downloads made **inside** a RUN step (apt, pip, git) are invisible to it and show up only in the node's network series above, which is why the two disagree.

## Cache writes

| stream | objects | bytes | first | last |
|---|---|---|---|---|
| sccache (compiler) | 14 | 5.7MB | +21s | +22m14s |
| Zot blobs (layer cache) | 0 | - | - | - |

## Published artifacts

```
  pytorch-wheel  346.2 MB  (31 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-30 11:24  gfx950    device-gfx950    2.16.0    10.2.0-full    346.2 MB  -                torch-2.16.0a0+git27e20e8.rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 29 older tag(s); ZOT_TAGS=0 for all
      latest
  triton-wheel  431.4 MB  (18 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-30 11:24  noarch    -                3.9.0     10.2.0-full    431.4 MB  -                triton-3.9.0+gitb7ddcf86.rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 16 older tag(s); ZOT_TAGS=0 for all
      latest
  aiter-wheel  157.0 MB  (31 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-30 11:24  gfx950    device-gfx950    2.16.0    10.2.0-full    157.0 MB  -                amd_aiter-0.1.34+rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 29 older tag(s); ZOT_TAGS=0 for all
      latest
  nixl-wheel  14.2 MB  (30 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-30 11:24  gfx950    device-gfx950    v1.6.0    10.2.0-full     14.2 MB  -                nixl-1.6.0+rocm10.2.0-py3-none-any.whl
      … 28 older tag(s); ZOT_TAGS=0 for all
      latest
  torchvision-wheel  1.6 MB  (24 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-30 11:24  gfx950    device-gfx950    v0.29.2   10.2.0-full      1.6 MB  -                torchvision-0.29.2+rocm10.2.0-py3-none-manylinux_2_39_x86_64.whl
      … 22 older tag(s); ZOT_TAGS=0 for all
      latest
  atom-wheel  49.2 MB  (40 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-30 11:24  gfx950    device-gfx950    v0.1.13   10.2.0-full     49.3 MB  -                atom-0.1.13+rocm10.2.0-cp314-none-manylinux_2_38_x86_64.whl
      … 38 older tag(s); ZOT_TAGS=0 for all
      latest
  cupy-wheel  46.0 MB  (29 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-30 11:24  gfx950    device-gfx950    v14.3.0   10.2.0-full     46.0 MB  -                cupy-14.3.0+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 27 older tag(s); ZOT_TAGS=0 for all
      latest
  vllm-wheel  74.6 MB  (42 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-30 11:24  gfx950    device-gfx950    v0.36.0   10.2.0-full     74.6 MB  -                vllm-0.36.0+rocm102-cp314-cp314-linux_x86_64.whl
      … 40 older tag(s); ZOT_TAGS=0 for all
      latest
  lmcache-wheel  10.3 MB  (44 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-30 11:24  gfx950    device-gfx950    v0.6.0    10.2.0-full     10.3 MB  -                lmcache-0.6.0+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 42 older tag(s); ZOT_TAGS=0 for all
      latest
  mori-wheel  17.2 MB  (26 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-30 11:24  gfx950    device-gfx950    v1.2.6    10.2.0-full     17.2 MB  -                amd_mori-1.2.6+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 24 older tag(s); ZOT_TAGS=0 for all
      latest
```

