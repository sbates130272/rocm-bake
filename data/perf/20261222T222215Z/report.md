# Warm parallel wheel build — 20261222T222215Z

- **started** Tue 22 Dec 2026 16:22:15 CST
- **arch** `gfx1151` · **commit** `2824315`
- **wall clock** 24m35s · **exit** 0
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
| snoc-gaming | 22% | 2% | 6.0GB | 50.4MB |
| snoc-strix | 100% | 15% | 15.4GB | 7.5GB |
| snoc-think | 42% | 2% | 116.2GB | 2.2GB |

## Per-target build steps

| target | node | start | build | total | prev total | change | cached |
|---|---|---|---|---|---|---|---|
| triton-wheel | snoc-strix | 00:00:03 | 2m36s | 7m28s | 6m46s | +10% | 2/26 |
| mori-wheel | snoc-think | 00:00:04 | 0s | 5s | 5s | +1% | 17/27 |
| cupy-wheel | snoc-think | 00:00:10 | 0s | 5s | 5s | +0% | 16/27 |
| pytorch-wheel | snoc-strix | 00:07:34 | 5m13s | 6m22s | 3m43s | +71% | 3/34 |
| pytorch | snoc-think | 00:13:57 | 28s | 57s | 58s | -0% | 2/22 |
| nixl-wheel | snoc-strix | 00:14:56 | 1m34s | 1m45s | 2m07s | -17% | 1/33 |
| atom-wheel | snoc-think | 00:14:56 | 4m33s | 5m41s | 5m52s | -3% | 2/33 |
| aiter-wheel | snoc-strix | 00:16:47 | 55s | 1m38s | 1m34s | +5% | 3/31 |
| lmcache-wheel | snoc-strix | 00:18:27 | 1m25s | 1m37s | 1m29s | +10% | 3/35 |
| torchvision-wheel | snoc-strix | 00:20:06 | 19s | 29s | 32s | -11% | 2/27 |
| vllm-wheel | snoc-strix | 00:20:36 | 2m59s | 3m59s | 3m50s | +4% | 4/41 |

*start* is elapsed from the beginning of this run, so it compares across runs. *build* is the span of the target's own steps; *total* is what the builder reported for it. The gap between them is setup plus cache export — which is why `change` is computed on *total*. A `*` marks a target whose previous run predates that measurement, so its comparison is build-vs-build and excludes the export on both sides.
*previous* is `20261222T214149Z`.

*buildkit transfer* is what BuildKit itself moved — context, layer pulls and exports. Downloads made **inside** a RUN step (apt, pip, git) are invisible to it and show up only in the node's network series above, which is why the two disagree.

## Cache writes

| stream | objects | bytes | first | last |
|---|---|---|---|---|
| sccache (compiler) | 145 | 28.7MB | +20s | +23m01s |
| Zot blobs (layer cache) | 0 | - | - | - |

## Published artifacts

```
  pytorch-wheel  430.9 MB  (31 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-21 19:35  gfx1151   device-gfx1151   2.16.0    10.2.0-full    430.9 MB  -                torch-2.16.0a0+git27e20e8.rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 29 older tag(s); ZOT_TAGS=0 for all
      latest
  triton-wheel  431.4 MB  (18 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-21 19:35  noarch    -                3.9.0     10.2.0-full    431.4 MB  -                triton-3.9.0+gitb7ddcf86.rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 16 older tag(s); ZOT_TAGS=0 for all
      latest
  aiter-wheel  155.0 MB  (31 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-21 19:35  gfx1151   device-gfx1151   2.16.0    10.2.0-full    155.0 MB  -                amd_aiter-0.1.33+rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 29 older tag(s); ZOT_TAGS=0 for all
      latest
  nixl-wheel  14.2 MB  (30 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-21 19:35  gfx1151   device-gfx1151   v1.6.0    10.2.0-full     14.2 MB  -                nixl-1.6.0+rocm10.2.0-py3-none-any.whl
      … 28 older tag(s); ZOT_TAGS=0 for all
      latest
  torchvision-wheel  1.6 MB  (24 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-21 19:35  gfx1151   device-gfx1151   v0.29.2   10.2.0-full      1.6 MB  -                torchvision-0.29.2+rocm10.2.0-py3-none-manylinux_2_39_x86_64.whl
      … 22 older tag(s); ZOT_TAGS=0 for all
      latest
  atom-wheel  34.8 MB  (38 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-21 19:35  gfx1151   device-gfx1151   v0.1.12   10.2.0-full     34.8 MB  -                atom-0.1.12+rocm10.2.0-cp314-none-manylinux_2_38_x86_64.whl
      … 36 older tag(s); ZOT_TAGS=0 for all
      latest
  cupy-wheel  46.1 MB  (29 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-21 19:35  gfx1151   device-gfx1151   v14.3.0   10.2.0-full     46.1 MB  -                cupy-14.3.0+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 27 older tag(s); ZOT_TAGS=0 for all
      latest
  vllm-wheel  92.3 MB  (40 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-21 19:35  gfx1151   device-gfx1151   v0.35.0   10.2.0-full     92.3 MB  -                vllm-0.35.0+rocm102-cp314-cp314-linux_x86_64.whl
      … 38 older tag(s); ZOT_TAGS=0 for all
      latest
  lmcache-wheel  10.2 MB  (42 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-21 19:35  gfx1151   device-gfx1151   v0.5.9    10.2.0-full     10.2 MB  -                lmcache-0.5.9+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 40 older tag(s); ZOT_TAGS=0 for all
      latest
  mori-wheel  13.5 MB  (24 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-21 19:35  gfx1151   device-gfx1151   v1.2.5    10.2.0-full     13.5 MB  -                amd_mori-1.2.5+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 22 older tag(s); ZOT_TAGS=0 for all
      latest
```

