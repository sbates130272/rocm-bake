# Warm parallel wheel build — 20261204T175033Z

- **started** Fri 04 Dec 2026 11:50:33 CST
- **arch** `gfx1201` · **commit** `6537ed8`
- **wall clock** 18m50s · **exit** 0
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
| snoc-strix | 99% | 15% | 12.8GB | 7.0GB |
| snoc-think | 47% | 3% | 116.4GB | 2.0GB |

## Per-target build steps

| target | node | start | build | total | prev total | change | cached |
|---|---|---|---|---|---|---|---|
| triton-wheel | snoc-strix | 00:00:02 | 0s | 5s | 7m01s | -99% | 16/27 |
| mori-wheel | snoc-think | 00:00:03 | 0s | 5s | 5s | -3% | 17/27 |
| pytorch-wheel | snoc-strix | 00:00:08 | 7m04s | 8m24s | 4m40s | +80% | 3/34 |
| cupy-wheel | snoc-think | 00:00:09 | 0s | 6s | 5s | +27% | 16/27 |
| pytorch | snoc-think | 00:08:34 | 23s | 52s | 52s | +1% | 2/22 |
| nixl-wheel | snoc-strix | 00:09:27 | 1m42s | 1m52s | 1m43s | +9% | 1/33 |
| atom-wheel | snoc-think | 00:09:28 | 4m21s | 5m24s | 5m55s | -9% | 2/33 |
| aiter-wheel | snoc-strix | 00:11:21 | 52s | 1m33s | 1m32s | +1% | 3/32 |
| lmcache-wheel | snoc-strix | 00:12:55 | 1m16s | 1m28s | 1m22s | +7% | 3/35 |
| torchvision-wheel | snoc-strix | 00:14:24 | 19s | 30s | 30s | +1% | 2/27 |
| vllm-wheel | snoc-strix | 00:14:55 | 2m56s | 3m52s | 3m43s | +4% | 4/41 |

*start* is elapsed from the beginning of this run, so it compares across runs. *build* is the span of the target's own steps; *total* is what the builder reported for it. The gap between them is setup plus cache export — which is why `change` is computed on *total*. A `*` marks a target whose previous run predates that measurement, so its comparison is build-vs-build and excludes the export on both sides.
*previous* is `20261204T172630Z`.

*buildkit transfer* is what BuildKit itself moved — context, layer pulls and exports. Downloads made **inside** a RUN step (apt, pip, git) are invisible to it and show up only in the node's network series above, which is why the two disagree.

## Cache writes

| stream | objects | bytes | first | last |
|---|---|---|---|---|
| sccache (compiler) | 139 | 28.7MB | +1m42s | +17m18s |
| Zot blobs (layer cache) | 0 | - | - | - |

## Published artifacts

```
  pytorch-wheel  379.0 MB  (25 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-04 10:49  gfx1201   device-gfx1201   2.15.0    10.2.0-full    379.0 MB  -                torch-2.15.0a0+git31a77fc.rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 23 older tag(s); ZOT_TAGS=0 for all
      latest
  triton-wheel  431.2 MB  (19 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-04 10:49  noarch    -                3.9.0     10.2.0-full    431.2 MB  -                triton-3.9.0+gitaad2a60d.rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 17 older tag(s); ZOT_TAGS=0 for all
      latest
  aiter-wheel  149.8 MB  (25 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-04 10:49  gfx1201   device-gfx1201   2.15.0    10.2.0-full    149.8 MB  -                amd_aiter-0.1.30.post1+rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 23 older tag(s); ZOT_TAGS=0 for all
      latest
  nixl-wheel  13.7 MB  (24 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-04 10:49  gfx1201   device-gfx1201   v1.5.2    10.2.0-full     13.7 MB  -                nixl-1.5.2+rocm10.2.0-py3-none-any.whl
      … 22 older tag(s); ZOT_TAGS=0 for all
      latest
  torchvision-wheel  1.6 MB  (23 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-04 10:49  gfx1201   device-gfx1201   v0.29.2   10.2.0-full      1.6 MB  -                torchvision-0.29.2+rocm10.2.0-py3-none-manylinux_2_39_x86_64.whl
      … 21 older tag(s); ZOT_TAGS=0 for all
      latest
  atom-wheel  33.2 MB  (32 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-04 10:49  gfx1201   device-gfx1201   v0.1.11   10.2.0-full     33.2 MB  -                atom-0.1.11+rocm10.2.0-cp314-none-manylinux_2_38_x86_64.whl
      … 30 older tag(s); ZOT_TAGS=0 for all
      latest
  cupy-wheel  41.6 MB  (23 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-04 10:49  gfx1201   device-gfx1201   v14.2.0   10.2.0-full     41.6 MB  -                cupy-14.2.0+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 21 older tag(s); ZOT_TAGS=0 for all
      latest
  vllm-wheel  84.6 MB  (30 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-04 10:49  gfx1201   device-gfx1201   v0.34.1rc0 10.2.0-full     84.6 MB  -                vllm-0.34.1rc0+rocm102-cp314-cp314-linux_x86_64.whl
      … 28 older tag(s); ZOT_TAGS=0 for all
      latest
  lmcache-wheel  10.2 MB  (37 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-04 10:49  gfx1201   device-gfx1201   v0.5.9    10.2.0-full     10.2 MB  -                lmcache-0.5.9+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 35 older tag(s); ZOT_TAGS=0 for all
      latest
  mori-wheel  13.5 MB  (23 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-04 10:49  gfx1201   device-gfx1201   v1.2.5    10.2.0-full     13.5 MB  -                amd_mori-1.2.5+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 21 older tag(s); ZOT_TAGS=0 for all
      latest
```

