# Warm parallel wheel build — 20261230T191815Z

- **started** Wed 30 Dec 2026 13:18:15 CST
- **arch** `gfx942` · **commit** `41ec28d`
- **wall clock** 28m18s · **exit** 0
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
| snoc-strix | 100% | 21% | 39.3GB | 7.5GB |
| snoc-think | 100% | 20% | 85.4GB | 3.0GB |

## Per-target build steps

| target | node | start | build | total | prev total | change | cached |
|---|---|---|---|---|---|---|---|
| triton-wheel | snoc-strix | 00:00:01 | 2m58s | 7m49s | 7m18s | +7% | 2/26 |
| mori-wheel | snoc-think | 00:00:02 | 1m21s | 1m34s | 1m33s | +0% | 2/27 |
| cupy-wheel | snoc-think | 00:01:37 | 0s | 7s | 7s | +11% | 16/27 |
| pytorch-wheel | snoc-strix | 00:07:52 | 3m07s | 4m11s | 3m05s | +36% | 4/34 |
| pytorch | snoc-think | 00:12:05 | 26s | 52s | 46s | +14% | 2/22 |
| nixl-wheel | snoc-strix | 00:12:58 | 1m47s | 1m58s | 1m54s | +3% | 1/33 |
| atom-wheel | snoc-think | 00:12:58 | 4m41s | 5m50s | 5m51s | -0% | 2/33 |
| aiter-wheel | snoc-strix | 00:14:57 | 56s | 1m41s | 1m39s | +2% | 3/31 |
| lmcache-wheel | snoc-strix | 00:16:43 | 1m28s | 1m38s | 1m39s | -0% | 3/35 |
| torchvision-wheel | snoc-strix | 00:18:27 | 31s | 41s | 34s | +23% | 2/27 |
| vllm-wheel | snoc-strix | 00:19:21 | 7m49s | 8m57s | 5m55s | +51% | 4/41 |

*start* is elapsed from the beginning of this run, so it compares across runs. *build* is the span of the target's own steps; *total* is what the builder reported for it. The gap between them is setup plus cache export — which is why `change` is computed on *total*. A `*` marks a target whose previous run predates that measurement, so its comparison is build-vs-build and excludes the export on both sides.
*previous* is `20261230T184843Z`.

*buildkit transfer* is what BuildKit itself moved — context, layer pulls and exports. Downloads made **inside** a RUN step (apt, pip, git) are invisible to it and show up only in the node's network series above, which is why the two disagree.

## Cache writes

| stream | objects | bytes | first | last |
|---|---|---|---|---|
| sccache (compiler) | 125 | 50.2MB | +42s | +26m24s |
| Zot blobs (layer cache) | 0 | - | - | - |

## Published artifacts

```
  pytorch-wheel  352.6 MB  (35 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-30 11:24  gfx1151   device-gfx1151   2.16.0    10.2.0-full    430.9 MB  -                torch-2.16.0a0+git27e20e8.rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 33 older tag(s); ZOT_TAGS=0 for all
      latest
  triton-wheel  431.4 MB  (18 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-30 11:24  noarch    -                3.9.0     10.2.0-full    431.4 MB  -                triton-3.9.0+gitb7ddcf86.rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 16 older tag(s); ZOT_TAGS=0 for all
      latest
  aiter-wheel  157.0 MB  (35 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-30 11:24  gfx1151   device-gfx1151   2.16.0    10.2.0-full    156.9 MB  -                amd_aiter-0.1.34+rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 33 older tag(s); ZOT_TAGS=0 for all
      latest
  nixl-wheel  14.2 MB  (34 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-30 11:24  gfx1151   device-gfx1151   v1.6.0    10.2.0-full     14.2 MB  -                nixl-1.6.0+rocm10.2.0-py3-none-any.whl
      … 32 older tag(s); ZOT_TAGS=0 for all
      latest
  torchvision-wheel  1.6 MB  (28 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-30 11:24  gfx1151   device-gfx1151   v0.29.2   10.2.0-full      1.6 MB  -                torchvision-0.29.2+rocm10.2.0-py3-none-manylinux_2_39_x86_64.whl
      … 26 older tag(s); ZOT_TAGS=0 for all
      latest
  atom-wheel  49.2 MB  (47 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-30 11:24  gfx1151   device-gfx1151   v0.1.13   10.2.0-full     49.3 MB  -                atom-0.1.13+rocm10.2.0-cp314-none-manylinux_2_38_x86_64.whl
      … 45 older tag(s); ZOT_TAGS=0 for all
      latest
  cupy-wheel  46.1 MB  (33 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-30 11:24  gfx1151   device-gfx1151   v14.3.0   10.2.0-full     46.1 MB  -                cupy-14.3.0+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 31 older tag(s); ZOT_TAGS=0 for all
      latest
  vllm-wheel  79.1 MB  (49 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-30 11:24  gfx1151   device-gfx1151   v0.36.0   10.2.0-full     88.7 MB  -                vllm-0.36.0+rocm102-cp314-cp314-linux_x86_64.whl
      … 47 older tag(s); ZOT_TAGS=0 for all
      latest
  lmcache-wheel  10.3 MB  (51 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-30 11:24  gfx1151   device-gfx1151   v0.6.0    10.2.0-full     10.3 MB  -                lmcache-0.6.0+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 49 older tag(s); ZOT_TAGS=0 for all
      latest
  mori-wheel  17.2 MB  (33 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-30 11:24  gfx1151   device-gfx1151   v1.2.6    10.2.0-full     17.2 MB  -                amd_mori-1.2.6+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 31 older tag(s); ZOT_TAGS=0 for all
      latest
```

