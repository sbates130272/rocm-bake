# Warm parallel wheel build — 20261204T225452Z

- **started** Fri 04 Dec 2026 16:54:52 CST
- **arch** `gfx1250` · **commit** `6537ed8`
- **wall clock** 20m14s · **exit** 0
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
| snoc-strix | 99% | 11% | 23.0GB | 6.9GB |
| snoc-think | 51% | 2% | 115.4GB | 3.8GB |

## Per-target build steps

| target | node | start | build | total | prev total | change | cached |
|---|---|---|---|---|---|---|---|
| triton-wheel | snoc-strix | 00:00:11 | 2s | 5m03s | 4m59s | +1% | 14/27 |
| mori-wheel | snoc-think | 00:00:12 | 0s | 5s | 1m34s | -94% | 17/27 |
| cupy-wheel | snoc-think | 00:00:18 | 0s | 5s | 3m17s | -97% | 16/27 |
| pytorch-wheel | snoc-strix | 00:05:16 | 3m02s | 4m13s | 4m22s | -3% | 2/34 |
| pytorch | snoc-think | 00:09:31 | 54s | 1m19s | 56s | +40% | 1/22 |
| nixl-wheel | snoc-strix | 00:10:51 | 1m25s | 1m36s | 2m08s | -25% | 1/33 |
| atom-wheel | snoc-think | 00:10:51 | 4m46s | 5m49s | 5m28s | +6% | 2/33 |
| aiter-wheel | snoc-strix | 00:12:28 | 51s | 1m31s | 1m32s | -1% | 2/32 |
| lmcache-wheel | snoc-strix | 00:14:00 | 1m17s | 1m28s | 1m28s | +1% | 3/35 |
| torchvision-wheel | snoc-strix | 00:15:29 | 19s | 29s | 31s | -6% | 2/27 |
| vllm-wheel | snoc-strix | 00:16:00 | 3m19s | 4m13s | 4m05s | +3% | 4/41 |

*start* is elapsed from the beginning of this run, so it compares across runs. *build* is the span of the target's own steps; *total* is what the builder reported for it. The gap between them is setup plus cache export — which is why `change` is computed on *total*. A `*` marks a target whose previous run predates that measurement, so its comparison is build-vs-build and excludes the export on both sides.
*previous* is `20261204T222753Z`.

*buildkit transfer* is what BuildKit itself moved — context, layer pulls and exports. Downloads made **inside** a RUN step (apt, pip, git) are invisible to it and show up only in the node's network series above, which is why the two disagree.

## Cache writes

| stream | objects | bytes | first | last |
|---|---|---|---|---|
| sccache (compiler) | 32 | 27.7MB | +6m18s | +18m47s |
| Zot blobs (layer cache) | 0 | - | - | - |

## Published artifacts

```
  pytorch-wheel  338.9 MB  (28 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-04 10:49  gfx1151   device-gfx1151   2.15.0    10.2.0-full    433.0 MB  -                torch-2.15.0a0+git31a77fc.rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 26 older tag(s); ZOT_TAGS=0 for all
      latest
  triton-wheel  431.2 MB  (19 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-04 10:49  noarch    -                3.9.0     10.2.0-full    431.2 MB  -                triton-3.9.0+gitaad2a60d.rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 17 older tag(s); ZOT_TAGS=0 for all
      latest
  aiter-wheel  149.7 MB  (28 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-04 10:49  gfx1151   device-gfx1151   2.15.0    10.2.0-full    149.8 MB  -                amd_aiter-0.1.30.post1+rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 26 older tag(s); ZOT_TAGS=0 for all
      latest
  nixl-wheel  13.7 MB  (27 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-04 10:49  gfx1151   device-gfx1151   v1.5.2    10.2.0-full     13.7 MB  -                nixl-1.5.2+rocm10.2.0-py3-none-any.whl
      … 25 older tag(s); ZOT_TAGS=0 for all
      latest
  torchvision-wheel  1.6 MB  (26 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-04 10:49  gfx1151   device-gfx1151   v0.29.2   10.2.0-full      1.6 MB  -                torchvision-0.29.2+rocm10.2.0-py3-none-manylinux_2_39_x86_64.whl
      … 24 older tag(s); ZOT_TAGS=0 for all
      latest
  atom-wheel  33.2 MB  (35 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-04 10:49  gfx1151   device-gfx1151   v0.1.11   10.2.0-full     33.2 MB  -                atom-0.1.11+rocm10.2.0-cp314-none-manylinux_2_38_x86_64.whl
      … 33 older tag(s); ZOT_TAGS=0 for all
      latest
  cupy-wheel  41.6 MB  (26 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-04 10:49  gfx1151   device-gfx1151   v14.2.0   10.2.0-full     41.4 MB  -                cupy-14.2.0+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 24 older tag(s); ZOT_TAGS=0 for all
      latest
  vllm-wheel  71.0 MB  (36 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-04 10:49  gfx1151   device-gfx1151   v0.34.1rc0 10.2.0-full     94.4 MB  -                vllm-0.34.1rc0+rocm102-cp314-cp314-linux_x86_64.whl
      … 34 older tag(s); ZOT_TAGS=0 for all
      latest
  lmcache-wheel  10.2 MB  (43 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-04 10:49  gfx1151   device-gfx1151   v0.5.9    10.2.0-full     10.2 MB  -                lmcache-0.5.9+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 41 older tag(s); ZOT_TAGS=0 for all
      latest
  mori-wheel  13.5 MB  (26 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-04 10:49  gfx1151   device-gfx1151   v1.2.5    10.2.0-full     13.5 MB  -                amd_mori-1.2.5+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 24 older tag(s); ZOT_TAGS=0 for all
      latest
```

