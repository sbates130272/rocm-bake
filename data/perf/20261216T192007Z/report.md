# Warm parallel wheel build — 20261216T192007Z

- **started** Wed 16 Dec 2026 13:20:07 CST
- **arch** `gfx950` · **commit** `33f88d1`
- **wall clock** 5m28s · **exit** 0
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
| snoc-gaming | 1% | 0% | 14.1GB | 12.0MB |
| snoc-strix | 100% | 14% | 111.1GB | 1.2GB |
| snoc-think | 2% | 1% | 118.6GB | 13.3MB |

## Per-target build steps

| target | node | start | build | total | prev total | change | cached |
|---|---|---|---|---|---|---|---|
| triton-wheel | snoc-strix | 00:00:02 | 0s | 5s | 5s | +2% | 16/27 |
| mori-wheel | snoc-think | 00:00:02 | 0s | 5s | 5s | -3% | 17/27 |
| pytorch-wheel | snoc-strix | 00:00:08 | 0s | 5s | 2m55s | -97% | 16/34 |
| cupy-wheel | snoc-think | 00:00:08 | 0s | 5s | 25s | -79% | 16/27 |
| pytorch | snoc-strix | 00:00:13 | 0s | 5s | 27s | -81% | 4/22 |
| nixl-wheel | snoc-strix | 00:00:19 | 0s | 5s | 1m50s | -95% | 22/33 |
| atom-wheel | snoc-think | 00:00:20 | 0s | 5s | 6m05s | -99% | 22/33 |
| aiter-wheel | snoc-strix | 00:00:25 | 43s | 1m22s | 50m41s | -97% | 3/32 |
| lmcache-wheel | snoc-think | 00:00:26 | 0s | 5s | 1m23s | -93% | 18/35 |
| torchvision-wheel | snoc-think | 00:00:34 | 0s | 5s | 51s | -90% | 16/27 |
| vllm-wheel | snoc-strix | 00:01:48 | 2m46s | 3m39s | - | - | 4/41 |

*start* is elapsed from the beginning of this run, so it compares across runs. *build* is the span of the target's own steps; *total* is what the builder reported for it. The gap between them is setup plus cache export — which is why `change` is computed on *total*. A `*` marks a target whose previous run predates that measurement, so its comparison is build-vs-build and excludes the export on both sides.
*previous* is `20261216T175916Z`.

*buildkit transfer* is what BuildKit itself moved — context, layer pulls and exports. Downloads made **inside** a RUN step (apt, pip, git) are invisible to it and show up only in the node's network series above, which is why the two disagree.

## Cache writes

| stream | objects | bytes | first | last |
|---|---|---|---|---|
| sccache (compiler) | 5 | 5.2MB | +3m24s | +4m01s |
| Zot blobs (layer cache) | 0 | - | - | - |

## Published artifacts

```
  pytorch-wheel  336.5 MB  (25 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx950    device-gfx950    2.15.0    10.2.0-full    336.5 MB  -                torch-2.15.0a0+git31a77fc.rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 23 older tag(s); ZOT_TAGS=0 for all
      latest
  triton-wheel  431.2 MB  (19 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  noarch    -                3.9.0     10.2.0-full    431.2 MB  -                triton-3.9.0+gitaad2a60d.rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 17 older tag(s); ZOT_TAGS=0 for all
      latest
  aiter-wheel  153.7 MB  (25 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx950    device-gfx950    2.15.0    10.2.0-full    153.7 MB  -                amd_aiter-0.1.32+rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 23 older tag(s); ZOT_TAGS=0 for all
      latest
  nixl-wheel  14.2 MB  (29 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx950    device-gfx950    v1.6.0    10.2.0-full     14.2 MB  -                nixl-1.6.0+rocm10.2.0-py3-none-any.whl
      … 27 older tag(s); ZOT_TAGS=0 for all
      latest
  torchvision-wheel  1.6 MB  (23 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx950    device-gfx950    v0.29.2   10.2.0-full      1.6 MB  -                torchvision-0.29.2+rocm10.2.0-py3-none-manylinux_2_39_x86_64.whl
      … 21 older tag(s); ZOT_TAGS=0 for all
      latest
  atom-wheel  34.7 MB  (33 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx950    device-gfx950    v0.1.12   10.2.0-full     34.8 MB  -                atom-0.1.12+rocm10.2.0-cp314-none-manylinux_2_38_x86_64.whl
      … 31 older tag(s); ZOT_TAGS=0 for all
      latest
  cupy-wheel  41.2 MB  (23 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx950    device-gfx950    v14.2.0   10.2.0-full     41.2 MB  -                cupy-14.2.0+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 21 older tag(s); ZOT_TAGS=0 for all
      latest
  vllm-wheel  83.3 MB  (39 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx950    device-gfx950    v0.35.0   10.2.0-full     83.3 MB  -                vllm-0.35.0+rocm102-cp314-cp314-linux_x86_64.whl
      … 37 older tag(s); ZOT_TAGS=0 for all
      latest
  lmcache-wheel  10.2 MB  (41 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx950    device-gfx950    v0.5.9    10.2.0-full     10.2 MB  -                lmcache-0.5.9+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 39 older tag(s); ZOT_TAGS=0 for all
      latest
  mori-wheel  13.5 MB  (23 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx950    device-gfx950    v1.2.5    10.2.0-full     13.5 MB  -                amd_mori-1.2.5+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 21 older tag(s); ZOT_TAGS=0 for all
      latest
```

