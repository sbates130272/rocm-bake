# Warm parallel wheel build — 20261201T154051Z

- **started** Tue 01 Dec 2026 09:40:51 CST
- **arch** `gfx942` · **commit** `3aa5959` (dirty)
- **wall clock** 19m10s · **exit** 0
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
| snoc-gaming | 29% | 4% | 10.5GB | 3.9GB |
| snoc-strix | 99% | 13% | 23.8GB | 19.7GB |
| snoc-think | 23% | 1% | 118.2GB | 390.0MB |

## Per-target build steps

| target | node | start | build | total | prev total | change | cached |
|---|---|---|---|---|---|---|---|
| triton-wheel | snoc-strix | 00:00:03 | 0s | 5s | 6m27s | -99% | 16/27 |
| mori-wheel | snoc-think | 00:00:03 | 0s | 5s | 2m32s | -96% | 17/27 |
| cupy-wheel | snoc-gaming | 00:00:03 | 5m38s | 9m59s | 9m53s | +1% | 1/27 |
| pytorch-wheel | snoc-strix | 00:00:09 | 0s | 5s | 23m37s | -100% | 16/34 |
| pytorch | snoc-think | 00:00:15 | 0s | 5s | 48s | -89% | 4/22 |
| nixl-wheel | snoc-strix | 00:00:22 | 1m54s | 2m05s | 34m02s | -94% | 1/33 |
| torchvision-wheel | snoc-think | 00:00:23 | 20s | 1m15s | 19m06s | -93% | 2/27 |
| aiter-wheel | snoc-think | 00:01:39 | 46s | 3m07s | 8m57s | -65% | 3/32 |
| atom-wheel | snoc-strix | 00:02:28 | 4m08s | 4m51s | 27m54s | -83% | 3/33 |
| lmcache-wheel | snoc-strix | 00:10:04 | 1m14s | 1m29s | - | - | 2/35 |
| vllm-wheel | snoc-strix | 00:11:34 | 6m37s | 7m36s | - | - | 4/41 |

*start* is elapsed from the beginning of this run, so it compares across runs. *build* is the span of the target's own steps; *total* is what the builder reported for it. The gap between them is setup plus cache export — which is why `change` is computed on *total*. A `*` marks a target whose previous run predates that measurement, so its comparison is build-vs-build and excludes the export on both sides.
*previous* is `20261201T140356Z`.

*buildkit transfer* is what BuildKit itself moved — context, layer pulls and exports. Downloads made **inside** a RUN step (apt, pip, git) are invisible to it and show up only in the node's network series above, which is why the two disagree.

## Cache writes

| stream | objects | bytes | first | last |
|---|---|---|---|---|
| sccache (compiler) | 109 | 51.9MB | +32s | +17m40s |
| Zot blobs (layer cache) | 0 | - | - | - |

## Published artifacts

```
  pytorch-wheel  342.5 MB  (26 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-11-30 21:40  gfx942    device-gfx942    2.15.0    10.2.0-full    342.5 MB  -                torch-2.15.0a0+git31a77fc.rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 24 older tag(s); ZOT_TAGS=0 for all
      latest
  triton-wheel  431.2 MB  (20 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-11-30 21:40  noarch    -                3.9.0     10.2.0-full    431.2 MB  -                triton-3.9.0+gitaad2a60d.rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 18 older tag(s); ZOT_TAGS=0 for all
      latest
  aiter-wheel  149.7 MB  (26 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-11-30 21:40  gfx942    device-gfx942    2.15.0    10.2.0-full    149.7 MB  -                amd_aiter-0.1.30+rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 24 older tag(s); ZOT_TAGS=0 for all
      latest
  nixl-wheel  13.7 MB  (25 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-11-30 21:40  gfx942    device-gfx942    v1.5.2    10.2.0-full     13.7 MB  -                nixl-1.5.2+rocm10.2.0-py3-none-any.whl
      … 23 older tag(s); ZOT_TAGS=0 for all
      latest
  torchvision-wheel  1.6 MB  (23 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-11-30 21:40  gfx942    device-gfx942    v0.29.2   10.2.0-full      1.6 MB  -                torchvision-0.29.2+rocm10.2.0-py3-none-manylinux_2_39_x86_64.whl
      … 21 older tag(s); ZOT_TAGS=0 for all
      latest
  atom-wheel  28.7 MB  (28 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-11-30 21:40  gfx942    device-gfx942    v0.1.10   10.2.0-full     28.7 MB  -                atom-0.1.10+rocm10.2.0-cp314-none-manylinux_2_38_x86_64.whl
      … 26 older tag(s); ZOT_TAGS=0 for all
      latest
  cupy-wheel  41.3 MB  (24 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-11-30 21:40  gfx942    device-gfx942    v14.2.0   10.2.0-full     41.3 MB  -                cupy-14.2.0+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 22 older tag(s); ZOT_TAGS=0 for all
      latest
  vllm-wheel  83.0 MB  (29 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-11-30 21:40  gfx942    device-gfx942    v0.34.0   10.2.0-full     83.0 MB  -                vllm-0.34.0+rocm102-cp314-cp314-linux_x86_64.whl
      … 27 older tag(s); ZOT_TAGS=0 for all
      latest
  lmcache-wheel  10.1 MB  (36 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-11-30 21:40  gfx942    device-gfx942    v0.5.8    10.2.0-full     10.1 MB  -                lmcache-0.5.8+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 34 older tag(s); ZOT_TAGS=0 for all
      latest
  mori-wheel  13.5 MB  (21 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-11-30 21:40  gfx942    device-gfx942    v1.2.5    10.2.0-full     13.5 MB  -                amd_mori-1.2.5+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 19 older tag(s); ZOT_TAGS=0 for all
      latest
```

