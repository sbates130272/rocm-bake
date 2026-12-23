# Warm parallel wheel build — 20261202T032449Z

- **started** Tue 01 Dec 2026 21:24:49 CST
- **arch** `gfx950` · **commit** `0001252`
- **wall clock** 19m14s · **exit** 0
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
| snoc-gaming | 30% | 3% | 12.7GB | 1.8GB |
| snoc-strix | 99% | 12% | 22.3GB | 9.6GB |
| snoc-think | 78% | 15% | 67.3GB | 2.4GB |

## Per-target build steps

| target | node | start | build | total | prev total | change | cached |
|---|---|---|---|---|---|---|---|
| triton-wheel | snoc-strix | 00:00:05 | 1m55s | 6m36s | 6m30s | +2% | 2/27 |
| mori-wheel | snoc-think | 00:00:05 | 7s | 13s | 13s | -1% | 15/27 |
| cupy-wheel | snoc-gaming | 00:00:07 | 0s | 6s | 6s | -1% | 16/27 |
| pytorch-wheel | snoc-strix | 00:06:42 | 3m25s | 4m25s | 4m17s | +3% | 4/34 |
| pytorch | snoc-think | 00:11:09 | 27s | 51s | 53s | -3% | 2/22 |
| nixl-wheel | snoc-strix | 00:12:01 | 1m44s | 1m57s | 1m39s | +18% | 1/33 |
| torchvision-wheel | snoc-think | 00:12:01 | 19s | 34s | 34s | +2% | 1/27 |
| aiter-wheel | snoc-gaming | 00:12:04 | 1m47s | 3m26s | 6m46s | -49% | 1/32 |
| atom-wheel | snoc-think | 00:12:37 | 4m30s | 5m32s | 5m24s | +3% | 2/33 |
| lmcache-wheel | snoc-strix | 00:13:59 | 1m17s | 1m28s | 1m26s | +2% | 2/35 |
| vllm-wheel | snoc-strix | 00:15:28 | 2m51s | 3m46s | 3m31s | +7% | 4/41 |

*start* is elapsed from the beginning of this run, so it compares across runs. *build* is the span of the target's own steps; *total* is what the builder reported for it. The gap between them is setup plus cache export — which is why `change` is computed on *total*. A `*` marks a target whose previous run predates that measurement, so its comparison is build-vs-build and excludes the export on both sides.
*previous* is `20261202T001828Z`.

*buildkit transfer* is what BuildKit itself moved — context, layer pulls and exports. Downloads made **inside** a RUN step (apt, pip, git) are invisible to it and show up only in the node's network series above, which is why the two disagree.

## Cache writes

| stream | objects | bytes | first | last |
|---|---|---|---|---|
| sccache (compiler) | 13 | 5.2MB | +12s | +17m44s |
| Zot blobs (layer cache) | 0 | - | - | - |

## Published artifacts

```
  pytorch-wheel  336.4 MB  (26 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-01 18:18  gfx1201   device-gfx1201   2.15.0    10.2.0-full    379.1 MB  -                torch-2.15.0a0+git31a77fc.rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 24 older tag(s); ZOT_TAGS=0 for all
      latest
  triton-wheel  431.2 MB  (19 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-01 18:18  noarch    -                3.9.0     10.2.0-full    431.2 MB  -                triton-3.9.0+gitaad2a60d.rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 17 older tag(s); ZOT_TAGS=0 for all
      latest
  aiter-wheel  149.8 MB  (26 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-01 18:18  gfx1201   device-gfx1201   2.15.0    10.2.0-full    149.7 MB  -                amd_aiter-0.1.30.post1+rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 24 older tag(s); ZOT_TAGS=0 for all
      latest
  nixl-wheel  13.7 MB  (25 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-01 18:18  gfx1201   device-gfx1201   v1.5.2    10.2.0-full     13.7 MB  -                nixl-1.5.2+rocm10.2.0-py3-none-any.whl
      … 23 older tag(s); ZOT_TAGS=0 for all
      latest
  torchvision-wheel  1.6 MB  (24 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-01 18:18  gfx1201   device-gfx1201   v0.29.2   10.2.0-full      1.6 MB  -                torchvision-0.29.2+rocm10.2.0-py3-none-manylinux_2_39_x86_64.whl
      … 22 older tag(s); ZOT_TAGS=0 for all
      latest
  atom-wheel  33.2 MB  (38 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-01 18:18  gfx1201   device-gfx1201   v0.1.11   10.2.0-full     33.2 MB  -                atom-0.1.11+rocm10.2.0-cp314-none-manylinux_2_38_x86_64.whl
      … 36 older tag(s); ZOT_TAGS=0 for all
      latest
  cupy-wheel  41.2 MB  (24 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-01 18:18  gfx1201   device-gfx1201   v14.2.0   10.2.0-full     41.6 MB  -                cupy-14.2.0+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 22 older tag(s); ZOT_TAGS=0 for all
      latest
  vllm-wheel  79.1 MB  (30 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-01 18:18  gfx1201   device-gfx1201   v0.34.0   10.2.0-full     79.3 MB  -                vllm-0.34.0+rocm102-cp314-cp314-linux_x86_64.whl
      … 28 older tag(s); ZOT_TAGS=0 for all
      latest
  lmcache-wheel  10.1 MB  (37 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-01 18:18  gfx1201   device-gfx1201   v0.5.8    10.2.0-full     10.1 MB  -                lmcache-0.5.8+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 35 older tag(s); ZOT_TAGS=0 for all
      latest
  mori-wheel  13.5 MB  (23 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-01 18:18  gfx1201   device-gfx1201   v1.2.5    10.2.0-full     13.5 MB  -                amd_mori-1.2.5+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 21 older tag(s); ZOT_TAGS=0 for all
      latest
```

