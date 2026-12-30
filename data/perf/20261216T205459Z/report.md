# Warm parallel wheel build — 20261216T205459Z

- **started** Wed 16 Dec 2026 14:54:59 CST
- **arch** `gfx1250` · **commit** `33f88d1`
- **wall clock** 19m46s · **exit** 0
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
| snoc-gaming | 3% | 0% | 14.1GB | 7.0MB |
| snoc-strix | 100% | 14% | 104.4GB | 5.8GB |
| snoc-think | 58% | 6% | 111.0GB | 2.3GB |

## Per-target build steps

| target | node | start | build | total | prev total | change | cached |
|---|---|---|---|---|---|---|---|
| triton-wheel | snoc-strix | 00:00:01 | 1m55s | 6m37s | 6m41s | -1% | 2/27 |
| mori-wheel | snoc-think | 00:00:02 | 0s | 5s | 5s | +0% | 17/27 |
| cupy-wheel | snoc-think | 00:00:08 | 0s | 5s | 5s | -0% | 16/27 |
| pytorch-wheel | snoc-strix | 00:06:40 | 2m40s | 3m46s | 3m50s | -2% | 4/34 |
| pytorch | snoc-strix | 00:10:27 | 24s | 38s | 58s | -35% | 2/22 |
| nixl-wheel | snoc-strix | 00:11:06 | 1m23s | 1m34s | 1m43s | -9% | 1/33 |
| atom-wheel | snoc-think | 00:11:07 | 5m05s | 6m15s | 5m51s | +7% | 2/33 |
| aiter-wheel | snoc-strix | 00:12:41 | 46s | 1m25s | 1m26s | -1% | 4/32 |
| lmcache-wheel | snoc-strix | 00:14:08 | 1m16s | 1m27s | 1m29s | -2% | 3/35 |
| torchvision-wheel | snoc-strix | 00:15:36 | 19s | 29s | 31s | -5% | 2/27 |
| vllm-wheel | snoc-strix | 00:16:07 | 2m42s | 3m38s | 4m08s | -12% | 4/41 |

*start* is elapsed from the beginning of this run, so it compares across runs. *build* is the span of the target's own steps; *total* is what the builder reported for it. The gap between them is setup plus cache export — which is why `change` is computed on *total*. A `*` marks a target whose previous run predates that measurement, so its comparison is build-vs-build and excludes the export on both sides.
*previous* is `20261216T202231Z`.

*buildkit transfer* is what BuildKit itself moved — context, layer pulls and exports. Downloads made **inside** a RUN step (apt, pip, git) are invisible to it and show up only in the node's network series above, which is why the two disagree.

## Cache writes

| stream | objects | bytes | first | last |
|---|---|---|---|---|
| sccache (compiler) | 12 | 5.2MB | +18s | +18m17s |
| Zot blobs (layer cache) | 0 | - | - | - |

## Published artifacts

```
  pytorch-wheel  338.9 MB  (28 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx1151   device-gfx1151   2.15.0    10.2.0-full    432.9 MB  -                torch-2.15.0a0+git31a77fc.rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 26 older tag(s); ZOT_TAGS=0 for all
      latest
  triton-wheel  431.2 MB  (19 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  noarch    -                3.9.0     10.2.0-full    431.2 MB  -                triton-3.9.0+gitaad2a60d.rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 17 older tag(s); ZOT_TAGS=0 for all
      latest
  aiter-wheel  153.7 MB  (28 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx1151   device-gfx1151   2.15.0    10.2.0-full    153.7 MB  -                amd_aiter-0.1.32+rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 26 older tag(s); ZOT_TAGS=0 for all
      latest
  nixl-wheel  14.2 MB  (32 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx1151   device-gfx1151   v1.6.0    10.2.0-full     14.2 MB  -                nixl-1.6.0+rocm10.2.0-py3-none-any.whl
      … 30 older tag(s); ZOT_TAGS=0 for all
      latest
  torchvision-wheel  1.6 MB  (26 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx1151   device-gfx1151   v0.29.2   10.2.0-full      1.6 MB  -                torchvision-0.29.2+rocm10.2.0-py3-none-manylinux_2_39_x86_64.whl
      … 24 older tag(s); ZOT_TAGS=0 for all
      latest
  atom-wheel  34.8 MB  (39 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx1151   device-gfx1151   v0.1.12   10.2.0-full     34.8 MB  -                atom-0.1.12+rocm10.2.0-cp314-none-manylinux_2_38_x86_64.whl
      … 37 older tag(s); ZOT_TAGS=0 for all
      latest
  cupy-wheel  41.6 MB  (26 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx1151   device-gfx1151   v14.2.0   10.2.0-full     41.4 MB  -                cupy-14.2.0+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 24 older tag(s); ZOT_TAGS=0 for all
      latest
  vllm-wheel  70.1 MB  (42 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx1151   device-gfx1151   v0.35.0   10.2.0-full     93.3 MB  -                vllm-0.35.0+rocm102-cp314-cp314-linux_x86_64.whl
      … 40 older tag(s); ZOT_TAGS=0 for all
      latest
  lmcache-wheel  10.2 MB  (44 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx1151   device-gfx1151   v0.5.9    10.2.0-full     10.2 MB  -                lmcache-0.5.9+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 42 older tag(s); ZOT_TAGS=0 for all
      latest
  mori-wheel  13.5 MB  (26 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx1151   device-gfx1151   v1.2.5    10.2.0-full     13.5 MB  -                amd_mori-1.2.5+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 24 older tag(s); ZOT_TAGS=0 for all
      latest
```

