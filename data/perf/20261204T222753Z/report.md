# Warm parallel wheel build — 20261204T222753Z

- **started** Fri 04 Dec 2026 16:27:53 CST
- **arch** `gfx1151` · **commit** `6537ed8`
- **wall clock** 20m15s · **exit** 0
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
| snoc-strix | 99% | 11% | 23.8GB | 8.6GB |
| snoc-think | 51% | 3% | 114.6GB | 2.7GB |

## Per-target build steps

| target | node | start | build | total | prev total | change | cached |
|---|---|---|---|---|---|---|---|
| triton-wheel | snoc-strix | 00:00:02 | 1s | 4m59s | 7m41s | -35% | 14/27 |
| mori-wheel | snoc-think | 00:00:02 | 1m19s | 1m34s | 6s | +1297% | 1/27 |
| cupy-wheel | snoc-think | 00:01:42 | 2m51s | 3m17s | 6s | +2976% | 2/27 |
| pytorch-wheel | snoc-strix | 00:05:02 | 3m00s | 4m22s | 4m25s | -1% | 2/34 |
| pytorch | snoc-think | 00:09:25 | 28s | 56s | 48s | +16% | 2/22 |
| nixl-wheel | snoc-strix | 00:10:22 | 1m57s | 2m08s | 1m38s | +31% | 1/33 |
| atom-wheel | snoc-think | 00:10:23 | 4m21s | 5m28s | 5m29s | -0% | 2/33 |
| aiter-wheel | snoc-strix | 00:12:31 | 50s | 1m32s | 1m30s | +2% | 2/32 |
| lmcache-wheel | snoc-strix | 00:14:04 | 1m16s | 1m28s | 1m28s | -0% | 3/35 |
| torchvision-wheel | snoc-strix | 00:15:33 | 21s | 31s | 29s | +8% | 2/27 |
| vllm-wheel | snoc-strix | 00:16:09 | 3m00s | 4m05s | 3m44s | +9% | 4/41 |

*start* is elapsed from the beginning of this run, so it compares across runs. *build* is the span of the target's own steps; *total* is what the builder reported for it. The gap between them is setup plus cache export — which is why `change` is computed on *total*. A `*` marks a target whose previous run predates that measurement, so its comparison is build-vs-build and excludes the export on both sides.
*previous* is `20261204T220012Z`.

*buildkit transfer* is what BuildKit itself moved — context, layer pulls and exports. Downloads made **inside** a RUN step (apt, pip, git) are invisible to it and show up only in the node's network series above, which is why the two disagree.

## Cache writes

| stream | objects | bytes | first | last |
|---|---|---|---|---|
| sccache (compiler) | 15 | 10.4MB | +1m03s | +18m36s |
| Zot blobs (layer cache) | 0 | - | - | - |

## Published artifacts

```
  pytorch-wheel  433.0 MB  (27 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-04 10:49  gfx1151   device-gfx1151   2.15.0    10.2.0-full    433.0 MB  -                torch-2.15.0a0+git31a77fc.rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 25 older tag(s); ZOT_TAGS=0 for all
      latest
  triton-wheel  431.2 MB  (19 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-04 10:49  noarch    -                3.9.0     10.2.0-full    431.2 MB  -                triton-3.9.0+gitaad2a60d.rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 17 older tag(s); ZOT_TAGS=0 for all
      latest
  aiter-wheel  149.8 MB  (27 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-04 10:49  gfx1151   device-gfx1151   2.15.0    10.2.0-full    149.8 MB  -                amd_aiter-0.1.30.post1+rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 25 older tag(s); ZOT_TAGS=0 for all
      latest
  nixl-wheel  13.7 MB  (26 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-04 10:49  gfx1151   device-gfx1151   v1.5.2    10.2.0-full     13.7 MB  -                nixl-1.5.2+rocm10.2.0-py3-none-any.whl
      … 24 older tag(s); ZOT_TAGS=0 for all
      latest
  torchvision-wheel  1.6 MB  (25 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-04 10:49  gfx1151   device-gfx1151   v0.29.2   10.2.0-full      1.6 MB  -                torchvision-0.29.2+rocm10.2.0-py3-none-manylinux_2_39_x86_64.whl
      … 23 older tag(s); ZOT_TAGS=0 for all
      latest
  atom-wheel  33.2 MB  (34 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-04 10:49  gfx1151   device-gfx1151   v0.1.11   10.2.0-full     33.2 MB  -                atom-0.1.11+rocm10.2.0-cp314-none-manylinux_2_38_x86_64.whl
      … 32 older tag(s); ZOT_TAGS=0 for all
      latest
  cupy-wheel  41.4 MB  (25 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-04 10:49  gfx1151   device-gfx1151   v14.2.0   10.2.0-full     41.4 MB  -                cupy-14.2.0+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 23 older tag(s); ZOT_TAGS=0 for all
      latest
  vllm-wheel  94.4 MB  (34 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-04 10:49  gfx1151   device-gfx1151   v0.34.1rc0 10.2.0-full     94.4 MB  -                vllm-0.34.1rc0+rocm102-cp314-cp314-linux_x86_64.whl
      … 32 older tag(s); ZOT_TAGS=0 for all
      latest
  lmcache-wheel  10.2 MB  (41 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-04 10:49  gfx1151   device-gfx1151   v0.5.9    10.2.0-full     10.2 MB  -                lmcache-0.5.9+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 39 older tag(s); ZOT_TAGS=0 for all
      latest
  mori-wheel  13.5 MB  (25 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-04 10:49  gfx1151   device-gfx1151   v1.2.5    10.2.0-full     13.5 MB  -                amd_mori-1.2.5+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 23 older tag(s); ZOT_TAGS=0 for all
      latest
```

