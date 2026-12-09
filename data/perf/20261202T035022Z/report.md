# Warm parallel wheel build — 20261202T035022Z

- **started** Tue 01 Dec 2026 21:50:22 CST
- **arch** `gfx1151` · **commit** `0001252`
- **wall clock** 21m32s · **exit** 0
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
| snoc-gaming | 30% | 3% | 12.6GB | 3.4GB |
| snoc-strix | 99% | 11% | 23.1GB | 10.2GB |
| snoc-think | 44% | 6% | 84.4GB | 2.4GB |

## Per-target build steps

| target | node | start | build | total | prev total | change | cached |
|---|---|---|---|---|---|---|---|
| triton-wheel | snoc-strix | 00:00:03 | 2m40s | 7m47s | 6m36s | +18% | 2/27 |
| mori-wheel | snoc-think | 00:00:04 | 2s | 7s | 13s | -43% | 15/27 |
| cupy-wheel | snoc-gaming | 00:00:06 | 0s | 6s | 6s | -1% | 16/27 |
| pytorch-wheel | snoc-strix | 00:07:52 | 2m57s | 4m26s | 4m25s | +0% | 4/34 |
| pytorch | snoc-think | 00:12:20 | 28s | 55s | 51s | +7% | 2/22 |
| nixl-wheel | snoc-strix | 00:13:16 | 2m39s | 2m50s | 1m57s | +45% | 1/33 |
| torchvision-wheel | snoc-think | 00:13:16 | 18s | 35s | 34s | +2% | 2/27 |
| atom-wheel | snoc-think | 00:13:53 | 4m28s | 5m38s | 5m32s | +2% | 2/33 |
| lmcache-wheel | snoc-strix | 00:16:07 | 1m13s | 1m24s | 1m28s | -5% | 2/35 |
| vllm-wheel | snoc-strix | 00:18:00 | 2m34s | 3m31s | 3m46s | -6% | 4/41 |

*start* is elapsed from the beginning of this run, so it compares across runs. *build* is the span of the target's own steps; *total* is what the builder reported for it. The gap between them is setup plus cache export — which is why `change` is computed on *total*. A `*` marks a target whose previous run predates that measurement, so its comparison is build-vs-build and excludes the export on both sides.
*previous* is `20261202T032449Z`.

*buildkit transfer* is what BuildKit itself moved — context, layer pulls and exports. Downloads made **inside** a RUN step (apt, pip, git) are invisible to it and show up only in the node's network series above, which is why the two disagree.

## Cache writes

| stream | objects | bytes | first | last |
|---|---|---|---|---|
| sccache (compiler) | 13 | 5.2MB | +32s | +20m04s |
| Zot blobs (layer cache) | 0 | - | - | - |

## Published artifacts

```
  pytorch-wheel  433.0 MB  (27 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-01 18:18  gfx1151   device-gfx1151   2.15.0    10.2.0-full    433.0 MB  -                torch-2.15.0a0+git31a77fc.rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 25 older tag(s); ZOT_TAGS=0 for all
      latest
  triton-wheel  431.2 MB  (19 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-01 18:18  noarch    -                3.9.0     10.2.0-full    431.2 MB  -                triton-3.9.0+gitaad2a60d.rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 17 older tag(s); ZOT_TAGS=0 for all
      latest
  aiter-wheel  149.8 MB  (27 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-01 18:18  gfx1151   device-gfx1151   2.15.0    10.2.0-full    149.8 MB  -                amd_aiter-0.1.30.post1+rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 25 older tag(s); ZOT_TAGS=0 for all
      latest
  nixl-wheel  13.7 MB  (26 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-01 18:18  gfx1151   device-gfx1151   v1.5.2    10.2.0-full     13.7 MB  -                nixl-1.5.2+rocm10.2.0-py3-none-any.whl
      … 24 older tag(s); ZOT_TAGS=0 for all
      latest
  torchvision-wheel  1.6 MB  (25 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-01 18:18  gfx1151   device-gfx1151   v0.29.2   10.2.0-full      1.6 MB  -                torchvision-0.29.2+rocm10.2.0-py3-none-manylinux_2_39_x86_64.whl
      … 23 older tag(s); ZOT_TAGS=0 for all
      latest
  atom-wheel  33.2 MB  (39 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-01 18:18  gfx1151   device-gfx1151   v0.1.11   10.2.0-full     33.2 MB  -                atom-0.1.11+rocm10.2.0-cp314-none-manylinux_2_38_x86_64.whl
      … 37 older tag(s); ZOT_TAGS=0 for all
      latest
  cupy-wheel  41.4 MB  (25 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-01 18:18  gfx1151   device-gfx1151   v14.2.0   10.2.0-full     41.4 MB  -                cupy-14.2.0+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 23 older tag(s); ZOT_TAGS=0 for all
      latest
  vllm-wheel  84.5 MB  (31 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-01 18:18  gfx1151   device-gfx1151   v0.34.0   10.2.0-full     84.5 MB  -                vllm-0.34.0+rocm102-cp314-cp314-linux_x86_64.whl
      … 29 older tag(s); ZOT_TAGS=0 for all
      latest
  lmcache-wheel  10.1 MB  (38 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-01 18:18  gfx1151   device-gfx1151   v0.5.8    10.2.0-full     10.1 MB  -                lmcache-0.5.8+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 36 older tag(s); ZOT_TAGS=0 for all
      latest
  mori-wheel  13.5 MB  (24 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-01 18:18  gfx1151   device-gfx1151   v1.2.5    10.2.0-full     13.5 MB  -                amd_mori-1.2.5+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 22 older tag(s); ZOT_TAGS=0 for all
      latest
```

