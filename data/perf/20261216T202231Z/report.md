# Warm parallel wheel build — 20261216T202231Z

- **started** Wed 16 Dec 2026 14:22:31 CST
- **arch** `gfx1151` · **commit** `33f88d1`
- **wall clock** 20m58s · **exit** 0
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
| snoc-gaming | 6% | 1% | 13.9GB | -105.5MB |
| snoc-strix | 99% | 14% | 104.5GB | 8.0GB |
| snoc-think | 43% | 3% | 114.3GB | 4.4GB |

## Per-target build steps

| target | node | start | build | total | prev total | change | cached |
|---|---|---|---|---|---|---|---|
| triton-wheel | snoc-strix | 00:00:02 | 2m00s | 6m41s | 6m29s | +3% | 2/27 |
| mori-wheel | snoc-think | 00:00:02 | 0s | 5s | 5s | +2% | 17/27 |
| cupy-wheel | snoc-think | 00:00:08 | 0s | 5s | 5s | +1% | 16/27 |
| pytorch-wheel | snoc-strix | 00:06:43 | 2m37s | 3m50s | 3m27s | +11% | 4/34 |
| pytorch | snoc-think | 00:10:35 | 31s | 58s | 52s | +11% | 1/22 |
| nixl-wheel | snoc-strix | 00:11:34 | 1m32s | 1m43s | 1m51s | -7% | 1/33 |
| atom-wheel | snoc-think | 00:11:34 | 4m35s | 5m51s | 5m44s | +2% | 2/33 |
| aiter-wheel | snoc-strix | 00:13:18 | 46s | 1m26s | 1m20s | +8% | 3/32 |
| lmcache-wheel | snoc-strix | 00:14:47 | 1m18s | 1m29s | 1m22s | +8% | 3/35 |
| torchvision-wheel | snoc-strix | 00:16:17 | 20s | 31s | 35s | -11% | 2/27 |
| vllm-wheel | snoc-strix | 00:16:49 | 3m08s | 4m08s | 3m49s | +8% | 4/41 |

*start* is elapsed from the beginning of this run, so it compares across runs. *build* is the span of the target's own steps; *total* is what the builder reported for it. The gap between them is setup plus cache export — which is why `change` is computed on *total*. A `*` marks a target whose previous run predates that measurement, so its comparison is build-vs-build and excludes the export on both sides.
*previous* is `20261216T194423Z`.

*buildkit transfer* is what BuildKit itself moved — context, layer pulls and exports. Downloads made **inside** a RUN step (apt, pip, git) are invisible to it and show up only in the node's network series above, which is why the two disagree.

## Cache writes

| stream | objects | bytes | first | last |
|---|---|---|---|---|
| sccache (compiler) | 12 | 5.2MB | +19s | +19m23s |
| Zot blobs (layer cache) | 0 | - | - | - |

## Published artifacts

```
  pytorch-wheel  432.9 MB  (27 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx1151   device-gfx1151   2.15.0    10.2.0-full    432.9 MB  -                torch-2.15.0a0+git31a77fc.rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 25 older tag(s); ZOT_TAGS=0 for all
      latest
  triton-wheel  431.2 MB  (19 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  noarch    -                3.9.0     10.2.0-full    431.2 MB  -                triton-3.9.0+gitaad2a60d.rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 17 older tag(s); ZOT_TAGS=0 for all
      latest
  aiter-wheel  153.6 MB  (27 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx1151   device-gfx1151   2.15.0    10.2.0-full    153.7 MB  -                amd_aiter-0.1.32+rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 25 older tag(s); ZOT_TAGS=0 for all
      latest
  nixl-wheel  14.2 MB  (31 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx1151   device-gfx1151   v1.6.0    10.2.0-full     14.2 MB  -                nixl-1.6.0+rocm10.2.0-py3-none-any.whl
      … 29 older tag(s); ZOT_TAGS=0 for all
      latest
  torchvision-wheel  1.6 MB  (25 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx1151   device-gfx1151   v0.29.2   10.2.0-full      1.6 MB  -                torchvision-0.29.2+rocm10.2.0-py3-none-manylinux_2_39_x86_64.whl
      … 23 older tag(s); ZOT_TAGS=0 for all
      latest
  atom-wheel  34.8 MB  (37 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx1151   device-gfx1151   v0.1.12   10.2.0-full     34.8 MB  -                atom-0.1.12+rocm10.2.0-cp314-none-manylinux_2_38_x86_64.whl
      … 35 older tag(s); ZOT_TAGS=0 for all
      latest
  cupy-wheel  41.4 MB  (25 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx1151   device-gfx1151   v14.2.0   10.2.0-full     41.4 MB  -                cupy-14.2.0+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 23 older tag(s); ZOT_TAGS=0 for all
      latest
  vllm-wheel  93.3 MB  (41 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx1151   device-gfx1151   v0.35.0   10.2.0-full     93.3 MB  -                vllm-0.35.0+rocm102-cp314-cp314-linux_x86_64.whl
      … 39 older tag(s); ZOT_TAGS=0 for all
      latest
  lmcache-wheel  10.2 MB  (43 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx1151   device-gfx1151   v0.5.9    10.2.0-full     10.2 MB  -                lmcache-0.5.9+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 41 older tag(s); ZOT_TAGS=0 for all
      latest
  mori-wheel  13.5 MB  (25 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx1151   device-gfx1151   v1.2.5    10.2.0-full     13.5 MB  -                amd_mori-1.2.5+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 23 older tag(s); ZOT_TAGS=0 for all
      latest
```

