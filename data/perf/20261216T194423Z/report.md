# Warm parallel wheel build — 20261216T194423Z

- **started** Wed 16 Dec 2026 13:44:23 CST
- **arch** `gfx1201` · **commit** `33f88d1`
- **wall clock** 20m20s · **exit** 0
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
| snoc-gaming | 2% | 0% | 14.1GB | 6.6MB |
| snoc-strix | 99% | 14% | 104.4GB | 7.7GB |
| snoc-think | 41% | 2% | 116.3GB | 2.1GB |

## Per-target build steps

| target | node | start | build | total | prev total | change | cached |
|---|---|---|---|---|---|---|---|
| triton-wheel | snoc-strix | 00:00:01 | 1m47s | 6m29s | 5s | +6970% | 3/27 |
| mori-wheel | snoc-think | 00:00:02 | 0s | 5s | 5s | +1% | 17/27 |
| cupy-wheel | snoc-think | 00:00:08 | 0s | 5s | 5s | -1% | 16/27 |
| pytorch-wheel | snoc-strix | 00:06:39 | 2m30s | 3m27s | 5s | +3799% | 3/34 |
| pytorch | snoc-think | 00:10:07 | 27s | 52s | 5s | +904% | 1/22 |
| nixl-wheel | snoc-strix | 00:11:01 | 1m40s | 1m51s | 5s | +2000% | 1/33 |
| atom-wheel | snoc-think | 00:11:01 | 4m37s | 5m44s | 5s | +6296% | 2/33 |
| aiter-wheel | snoc-strix | 00:12:53 | 43s | 1m20s | 1m22s | -3% | 3/32 |
| lmcache-wheel | snoc-strix | 00:14:13 | 1m12s | 1m22s | 5s | +1373% | 3/35 |
| torchvision-wheel | snoc-strix | 00:15:55 | 24s | 35s | 5s | +557% | 2/27 |
| vllm-wheel | snoc-strix | 00:16:30 | 2m54s | 3m49s | 3m39s | +4% | 4/41 |

*start* is elapsed from the beginning of this run, so it compares across runs. *build* is the span of the target's own steps; *total* is what the builder reported for it. The gap between them is setup plus cache export — which is why `change` is computed on *total*. A `*` marks a target whose previous run predates that measurement, so its comparison is build-vs-build and excludes the export on both sides.
*previous* is `20261216T192007Z`.

*buildkit transfer* is what BuildKit itself moved — context, layer pulls and exports. Downloads made **inside** a RUN step (apt, pip, git) are invisible to it and show up only in the node's network series above, which is why the two disagree.

## Cache writes

| stream | objects | bytes | first | last |
|---|---|---|---|---|
| sccache (compiler) | 14 | 5.2MB | +7s | +18m52s |
| Zot blobs (layer cache) | 0 | - | - | - |

## Published artifacts

```
  pytorch-wheel  379.0 MB  (26 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx1201   device-gfx1201   2.15.0    10.2.0-full    379.0 MB  -                torch-2.15.0a0+git31a77fc.rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 24 older tag(s); ZOT_TAGS=0 for all
      latest
  triton-wheel  431.2 MB  (19 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  noarch    -                3.9.0     10.2.0-full    431.2 MB  -                triton-3.9.0+gitaad2a60d.rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 17 older tag(s); ZOT_TAGS=0 for all
      latest
  aiter-wheel  153.7 MB  (26 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx1201   device-gfx1201   2.15.0    10.2.0-full    153.7 MB  -                amd_aiter-0.1.32+rocm10.2.0-cp314-cp314-linux_x86_64.whl
      … 24 older tag(s); ZOT_TAGS=0 for all
      latest
  nixl-wheel  14.2 MB  (30 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx1201   device-gfx1201   v1.6.0    10.2.0-full     14.2 MB  -                nixl-1.6.0+rocm10.2.0-py3-none-any.whl
      … 28 older tag(s); ZOT_TAGS=0 for all
      latest
  torchvision-wheel  1.6 MB  (24 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx1201   device-gfx1201   v0.29.2   10.2.0-full      1.6 MB  -                torchvision-0.29.2+rocm10.2.0-py3-none-manylinux_2_39_x86_64.whl
      … 22 older tag(s); ZOT_TAGS=0 for all
      latest
  atom-wheel  34.8 MB  (35 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx1201   device-gfx1201   v0.1.12   10.2.0-full     34.8 MB  -                atom-0.1.12+rocm10.2.0-cp314-none-manylinux_2_38_x86_64.whl
      … 33 older tag(s); ZOT_TAGS=0 for all
      latest
  cupy-wheel  41.6 MB  (24 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx1201   device-gfx1201   v14.2.0   10.2.0-full     41.6 MB  -                cupy-14.2.0+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 22 older tag(s); ZOT_TAGS=0 for all
      latest
  vllm-wheel  86.7 MB  (40 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx1201   device-gfx1201   v0.35.0   10.2.0-full     86.8 MB  -                vllm-0.35.0+rocm102-cp314-cp314-linux_x86_64.whl
      … 38 older tag(s); ZOT_TAGS=0 for all
      latest
  lmcache-wheel  10.2 MB  (42 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx1201   device-gfx1201   v0.5.9    10.2.0-full     10.2 MB  -                lmcache-0.5.9+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 40 older tag(s); ZOT_TAGS=0 for all
      latest
  mori-wheel  13.5 MB  (24 tags)
      published         arch      extra            version   rocm          size       build            wheel
      2026-12-16 11:16  gfx1201   device-gfx1201   v1.2.5    10.2.0-full     13.5 MB  -                amd_mori-1.2.5+rocm10.2.0-cp314-cp314-manylinux_2_39_x86_64.whl
      … 22 older tag(s); ZOT_TAGS=0 for all
      latest
```

