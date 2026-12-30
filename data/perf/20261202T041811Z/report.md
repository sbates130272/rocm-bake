# Warm parallel wheel build — 20261202T041811Z

- **started** Tue 01 Dec 2026 22:18:11 CST
- **arch** `gfx1250` · **commit** `0001252`
- **wall clock** 20m42s · **exit** 0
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
| snoc-strix | 99% | 11% | 23.8GB | 7.3GB |
| snoc-think | 86% | 13% | 84.4GB | 2.1GB |

## Per-target build steps

| target | node | start | build | total | prev total | change | cached |
|---|---|---|---|---|---|---|---|
| triton-wheel | snoc-strix | 00:00:07 | 2m10s | 7m03s | 7m47s | -10% | 3/27 |
| mori-wheel | snoc-think | 00:00:07 | 4s | 9s | 7s | +29% | 15/27 |
| cupy-wheel | snoc-think | 00:00:36 | 0s | 5s | 6s | -13% | 16/27 |
| pytorch-wheel | snoc-strix | 00:07:10 | 2m52s | 3m49s | 4m26s | -14% | 4/34 |
| pytorch | snoc-think | 00:11:03 | 27s | 54s | 55s | -2% | 2/22 |
| nixl-wheel | snoc-strix | 00:12:02 | 1m24s | 1m34s | 2m50s | -44% | 1/33 |
| atom-wheel | snoc-think | 00:12:03 | 5m09s | 6m19s | 5m38s | +12% | 2/33 |
| aiter-wheel | snoc-strix | 00:13:38 | 47s | 1m26s | - | - | 3/32 |
| lmcache-wheel | snoc-strix | 00:15:05 | 1m20s | 1m31s | 1m24s | +9% | 3/35 |
| torchvision-wheel | snoc-strix | 00:16:37 | 16s | 27s | 35s | -23% | 2/27 |
| vllm-wheel | snoc-strix | 00:17:04 | 2m37s | 3m36s | 3m31s | +2% | 4/41 |

*start* is elapsed from the beginning of this run, so it compares across runs. *build* is the span of the target's own steps; *total* is what the builder reported for it. The gap between them is setup plus cache export — which is why `change` is computed on *total*. A `*` marks a target whose previous run predates that measurement, so its comparison is build-vs-build and excludes the export on both sides.
*previous* is `20261202T035022Z`.

*buildkit transfer* is what BuildKit itself moved — context, layer pulls and exports. Downloads made **inside** a RUN step (apt, pip, git) are invisible to it and show up only in the node's network series above, which is why the two disagree.

## Cache writes

| stream | objects | bytes | first | last |
|---|---|---|---|---|
| sccache (compiler) | 12 | 5.2MB | +12s | +19m11s |
| Zot blobs (layer cache) | 0 | - | - | - |

## Published artifacts

```
  pytorch-wheel  338.9 MB  (28 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-01 18:18  gfx1151   device-gfx1151   2.15.0    10.2.0-full    433.0 MB  -                torch-2.15.0a0+git31a77fc.rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 26 older tag(s); ZOT_TAGS=0 for all
      latest
  triton-wheel  431.2 MB  (19 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-01 18:18  noarch    -                3.9.0     10.2.0-full    431.2 MB  -                triton-3.9.0+gitaad2a60d.rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 17 older tag(s); ZOT_TAGS=0 for all
      latest
  aiter-wheel  149.8 MB  (28 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-01 18:18  gfx1151   device-gfx1151   2.15.0    10.2.0-full    149.8 MB  -                amd_aiter-0.1.30.post1+rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 26 older tag(s); ZOT_TAGS=0 for all
      latest
  nixl-wheel  13.7 MB  (27 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-01 18:18  gfx1151   device-gfx1151   v1.5.2    10.2.0-full     13.7 MB  -                nixl-1.5.2+rocm10.2.0-py3-none-any.whl
      … 25 older tag(s); ZOT_TAGS=0 for all
      latest
  torchvision-wheel  1.6 MB  (26 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-01 18:18  gfx1151   device-gfx1151   v0.29.2   10.2.0-full      1.6 MB  -                torchvision-0.29.2+rocm10.2.0-py3-none-manylinux_2_39_x86_64.whl
      … 24 older tag(s); ZOT_TAGS=0 for all
      latest
  atom-wheel  33.2 MB  (40 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-01 18:18  gfx1151   device-gfx1151   v0.1.11   10.2.0-full     33.2 MB  -                atom-0.1.11+rocm10.2.0-cp314-none-manylinux_2_38_x86_64.whl
      … 38 older tag(s); ZOT_TAGS=0 for all
      latest
  cupy-wheel  41.6 MB  (26 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-01 18:18  gfx1151   device-gfx1151   v14.2.0   10.2.0-full     41.4 MB  -                cupy-14.2.0+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 24 older tag(s); ZOT_TAGS=0 for all
      latest
  vllm-wheel  67.1 MB  (32 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-01 18:18  gfx1151   device-gfx1151   v0.34.0   10.2.0-full     84.5 MB  -                vllm-0.34.0+rocm102-cp314-cp314-linux_x86_64.whl
      … 30 older tag(s); ZOT_TAGS=0 for all
      latest
  lmcache-wheel  10.1 MB  (39 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-01 18:18  gfx1151   device-gfx1151   v0.5.8    10.2.0-full     10.1 MB  -                lmcache-0.5.8+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 37 older tag(s); ZOT_TAGS=0 for all
      latest
  mori-wheel  13.5 MB  (25 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-01 18:18  gfx1151   device-gfx1151   v1.2.5    10.2.0-full     13.5 MB  -                amd_mori-1.2.5+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 23 older tag(s); ZOT_TAGS=0 for all
      latest
```

