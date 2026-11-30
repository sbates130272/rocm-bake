# Emulated Serving: One vLLM Wheel, No GPU

Every ROCm vLLM artifact here is welded to one card. The HIP
extensions carry code objects for a single architecture, so `gfx950`
and `gfx1201` need separate wheels, separate indexes and separate
releases — and a machine with no supported AMD GPU can install none of
them.

This lane builds the other kind: **one wheel for every architecture,
with no device code at all**, and an emulator that makes it still
serve.

```bash
make push-emu BUILDER=snoc-pool    # build and publish both targets
make emu-load && make emu-test     # serve a model and prove it emulated
```

## What It Is

Two things, built together by
[`docker/Dockerfile.vllm-emu`](https://github.com/sbates130272/rocm-bake/blob/main/docker/Dockerfile.vllm-emu):

**vLLM with no backend.** `VLLM_TARGET_DEVICE=empty` takes `setup.py`
down its `_no_device()` path — no CMake, no HIP, no CUDA, requirements
collapsed to `requirements/common.txt`, and the version suffixed
`+empty`. The result contains no compiled code at all, so it ships as
`py3-none-any`: not merely independent of the card, independent of the
machine.

That is one better than intended. The aim was a manylinux wheel, on
the theory that `setup.py`'s Rust frontend extension would be the one
piece of native code left. It is not: that extension is built with
`optional=not should_require_rust_frontend()` and
`VLLM_REQUIRE_RUST_FRONTEND` is unset, so it is skipped — and it is
opt-in at runtime too (`VLLM_USE_RUST_FRONTEND` defaults to `0`; only
`--grpc-port` and `vllm bench serve` consult it). Forcing it to build
would buy an unused feature at the cost of pinning the wheel to
x86_64. The build decides the tag by looking inside the archive rather
than asserting it, and keeps the auditwheel path for the day upstream
makes the extension mandatory.

**[LLM-Emu](https://github.com/AKafakA/llm-emu).** A profile-driven
emulator, from the MLArchSys@ISCA poster of the same name. It replaces
vLLM's GPU forward pass with a latency draw from a *profile pack*
captured once on real hardware. The scheduler, HTTP stack, admission
control, tokenizer and output pipeline are vLLM's own code, running
unmodified. Weights are never materialised — `GPUModelRunner.load_model`
is stubbed — so nothing is downloaded beyond a model's config and
tokenizer, and nothing is allocated on a device that is not there.

The result serves. It schedules, batches, admits, streams, and answers
`/v1/completions`, on any x86 box.

## Why This Repo Wants It

Three things it buys:

**A serving lane that can be exercised anywhere.** The ROCm stack is
tested end to end only where there is a card — `make serve-test` on a
GPU node, by hand — and in CI `vllm`'s verification stops at "it
imports"; `atom-vllm` ships with its plugin disabled and says so. This
and the [CPU lane](cpu.md) are the only serving artifacts in the repo
that are tested end to end in CI, on a free runner, before anything is
published.
See [`.github/workflows/emu.yml`][ci].

**An installable vLLM for machines without AMD hardware.** Laptops,
CI, a developer reading the scheduler. Published under its own index;
see [below](#publishing).

**A scheduler and serving-stack testbed.** Admission policy, batching
behaviour, queueing under load — all of that is vLLM's real code here,
and all of it is observable without a card.

## What It Does Not Tell You

Worth being blunt, because the output looks like a benchmark:

- **The `gfx1250` pack is not a measurement of this repo's stack.** The
  image installs one pack, chosen by `EMU_ARCH`, and the default is
  `gfx1151`, whose timings were measured on a Radeon 8060S. With the
  `gfx1250` pack the emulated device
  presents as an **AMD Instinct MI455X** — 432 GiB of HBM4 and 256 CDNA 5
  compute units, AMD's published figures — but every latency in the pack
  was captured on an **NVIDIA A40**. The pack is relabelled, not
  re-measured, and says so in its own `rocm_bake_provenance` block.
  Nothing in it tells you anything about MI455X, gfx1250, our PyTorch,
  our AITER or our Triton. More accurate estimates are expected later;
  until then these are placeholders.
- **The memory figure is a datasheet number, not a measured one.** A
  real device reports less than its nominal capacity once ECC and
  firmware reservations come out — the A40 this pack came from is a
  48 GiB card reporting 47,709,159,424 bytes, which is 44.43 GiB, or
  92.6%. So the KV cache sized from 432 GiB is optimistic, and
  `rocminfo` should replace it as soon as anyone has the part.
- **No kernel runs.** There is nothing here to profile, optimise or
  regress. A faster kernel changes nothing a run reports.
- **No accuracy signal.** The emulator emits a fixed filler token. The
  text coming back is not model output and is not meant to be read.
  [CPU serving](cpu.md) is the complement: real weights and real
  tokens on the same GPU-free footing, and no latency claim at all.
- **Fidelity is the pack's, not ours.** Upstream reports TPOT and ITL
  within ~1% of real runs and TTFT within ~10% at low request rates —
  for the model and hardware a pack was captured on. Serving a model
  the pack does not describe is extrapolation.

A pack measured on one of this repo's own targets has to be captured
there, from a real vLLM on a real GPU. One has been: the `gfx1151`
pack, on a Radeon 8060S. `gfx1250` has no card to capture on. See
[Capturing a pack](#capturing-a-pack).

### The shipped pack is reduced

Upstream's file is 11 MB; the one in the image is 836 KB. Half of that
saving is lossless: `step_cycle_2d_distribution` is a verbatim
duplicate of the prefill and decode tables merged — 46,166 + 232,234 =
278,400 samples — and the oracle never reads it while both of those
exist. The build refuses to drop it when they do not.

The rest is quantisation. Each bucket keeps 64 quantiles of itself
rather than all 556,800 raw measurements, which samples the same
distribution: the oracle draws with `random.choice()`, so a uniform
draw over evenly spaced quantiles is inverse-transform sampling of the
empirical CDF. Min and max are preserved exactly, so the tails survive.
Measured over 20,000 draws per query against the original, medians
agree within 0.01% on the common decode buckets; the worst case is
−0.75% on the median and +2.47% at p95, on the heaviest prefill bucket.

64 is not arbitrary. Adaptive-K pooling grows its neighbourhood until
the cumulative sample count reaches
`VLLM_EMULATOR_ORACLE_MIN_SAMPLES` — default 30 — and counts
`len(samples)`, so anything at or above that floor leaves pooling
decisions unchanged. Below it, the oracle would quietly start merging
neighbouring batch shapes.

### Two known defects in the emulator's output

Found by audit rather than by hitting them, both in LLM-Emu's executor
hook, both non-fatal and both invisible to a short smoke test. Neither
is fixed yet; they are recorded here so results are not read as cleaner
than they are.

**Chunked prefill emits a phantom token.** The hook decides which
requests are mid-prefill by iterating `scheduled_new_reqs` only, so
chunks 2..n of a long prompt — which arrive in `scheduled_cached_reqs`
— are treated as decode steps and get a filler token appended. A prompt
longer than the per-step token budget therefore accumulates extra
output tokens mid-prefill, and can reach `max_tokens` or a stop check
early. Short prompts never hit it.

**Logprobs rows are indexed against the wrong batch.** The hook builds
its `LogprobsLists` arrays with one row per request that produced a
token, while vLLM's scheduler indexes them by position in the full
batch. With logprobs requested and any request mid-prefill in the same
step, rows are attributed to the wrong requests.

## How The Wiring Works

LLM-Emu ships its vLLM integration as a unified diff against vLLM
**0.18.1**; this repo pins **v0.34.0**. Measured against **v0.33.0**, the
pin at the time, five of seven hunks in `vllm/v1/engine/core.py` and one
of four in `vllm/v1/executor/uniproc_executor.py` fail to apply, and the
`scheduler.py` hunk turns out to add an unused import and two blank
lines. Upstream says as much: regenerating the patch is expected on
every vLLM bump.

Doing that each time is what this repo avoids. Instead
[`docker/vllm-emu-shim/`][shim] applies the wiring to vLLM's *classes*
at plugin-load time, through the same meta-path import hook LLM-Emu
already uses for `GPUModelRunner` and `gpu_worker` in `cuda_mock.py`.
Nothing patches vLLM's source, so a `VLLM_REF` bump cannot leave a
stale diff behind.

It also turns out to need far less than the diff carries. Of ~170
patched lines, about 25 matter for emulation:

| What | Where |
| --- | --- |
| attach the executor hook | `UniProcExecutor.__init__` |
| hand the step to the oracle | `UniProcExecutor.execute_model` |
| return the oracle's pending Future | `UniProcExecutor.sample_tokens` |
| release it | `UniProcExecutor.shutdown` |
| survive an empty batch | `EngineCore.step_with_batch_queue` |

The rest is `StepCycleTracer` instrumentation for *capturing* a pack on
a real GPU, which we consume rather than produce.

The third row is not cosmetic: the async engine needs a **pending**
Future while the next batch is scheduled, so the hook's timer Future
has to reach the engine rather than a resolved stand-in.

### When vLLM moves

The shim makes assumptions — that those methods still take `non_block`,
that `EngineCore` still raises `RuntimeError("unexpected error")` on
the empty-batch path. Assumptions in a comment are facts about one day,
so `vllm-emu-selftest` re-measures each of them, the same way
`docker/wheel-verdict.py` re-measures the manylinux verdicts. It runs
inside the image build and again at the top of `make emu-test`, so a
bump that invalidates one fails loudly rather than serving wrongly.

## Publishing

One index per device, named **`emu-<gfx>`**, each with its own release:

```bash
make emu-index          # fetch from Zot, build a PEP 503 index per device
make emu-index-check    # install each in a throwaway venv and import it
make emu-publish-dry
make emu-publish        # a release and a gh-pages index per device
```

| index | pack | timings |
| --- | --- | --- |
| `emu-gfx1151` | `vllm-emu-pack-gfx1151` | measured on an AMD Radeon 8060S |
| `emu-gfx1250` | `vllm-emu-pack-gfx1250` | an NVIDIA A40's, relabelled |

**One pack per index, and that is a constraint rather than a
convention.** The shim uses a pack only when exactly one is installed,
and the generated `rocm-torch` metapackage pins every wheel in its
index — so an index carrying two packs resolves to a server that comes
up on LLM-Emu's fallback device. The wheel image builds every pack;
`make emu-index` drops the ones each index must not carry, and narrows
`wheels-arch.txt` to match so `wheelindex.py` still checks the
directory against something true.

**Not the plain `gfx` names.** `data/wheels/gfx1151/` is the ROCm wheel
index for that card. Putting `vllm 0.33.0+empty` beside
`vllm 0.34.0+rocm102` is the collision this lane exists to avoid,
one directory further down.

### Installing from it needs a torch

The index does not contain one, and the metapackage does not pin one:

```text
rocm-torch 10.1.0+emu.gfx1151.<digest>  (extra: device-emu-gfx1151)
  llm-emu==0.1.0
  vllm==0.33.0+empty
  vllm-emu-shim==0.1.0
  vllm-emu-pack-gfx1151==0.1.0+<ref>
```

vLLM built with `VLLM_TARGET_DEVICE=empty` resolves its dependencies
from `requirements/common.txt`, which names no torch at all, so nothing
drags one in behind the metapackage. Installing it alone gives you a
vLLM that cannot `import vllm`.

(The fourth wheel is the profile pack. It ships separately from the
shim because a pack describes one device and the shim describes none —
the shim is byte-identical whatever is being emulated, so bundling
would give two devices the same wheel filename with different
contents. The pack registers a `vllm_emu_shim.profile_packs` entry
point and the shim resolves it at interpreter startup, through a
`.pth` file, so installing it is the whole configuration step; install
two and the shim says so and asks you to set
`VLLM_EMULATOR_PROFILE_PACK` yourself. Startup rather than the shim's
own import, because LLM-Emu reads the variable when vLLM loads platform
plugins, which is earlier: resolved any later, the API server and the
engine core disagree about which device they are emulating. The `.pth`
does nothing unless the emulator is switched on.)

That is deliberate rather than an omission. PyPI's torch for linux
x86-64 is the CUDA build, and pinning it would pull the whole `nvidia-*`
dependency set into a lane whose entire point is that it needs no GPU.
Which torch belongs here is yours to choose — the CPU build, or this
repo's ROCm one from a per-card index if you want the emulator beside a
real stack. So the install is two steps:

```bash
pip install --index-url https://download.pytorch.org/whl/cpu torch

pip install \
  --index-url https://sbates130272.github.io/rocm-bake/data/wheels/emu-gfx1151/ \
  --extra-index-url https://pypi.org/simple \
  "rocm-torch[device-emu-gfx1151]"
```

`make emu-index-check` runs exactly that against the freshly built
index, then imports vLLM and runs `vllm-emu-selftest` — because an
index that resolves and cannot run is the failure this check exists to
catch, and `pip list` alone never notices it.

Nothing in `wheelindex.py` or `wheelpublish.sh` inspects the
architecture string beyond using it — it becomes the index directory,
the `device-<arch>` extra, and the release name — so the existing
machinery carries this lane unchanged.

**It is deliberately not in the per-arch indexes.** An index holding
both `vllm 0.34.0+rocm102` and `vllm 0.33.0+empty` would let pip
resolve the emulator build for someone installing
`rocm-torch[device-gfx950]`: a vLLM that cannot run a kernel, handed to
someone who asked for a card. One name, one index, no overlap — which
is also why `vllm-emu-wheel` is absent from `WHEEL_REPOS`.

## Capturing A Pack

The capture side is the per-arch `vllm` image with the shim installed
(`vllm-emu-capture`) and step tracing switched on. It records one line
per engine step — the batch's shape and how long the device spent on
it — in the trace format LLM-Emu's pack builder reads.

```bash
make push-vllm-emu-capture PYTORCH_ROCM_ARCH=gfx1151 BUILDER=<node>
make emu-capture-serve GPU_HOST=<node> SERVE_MODEL=Qwen/Qwen3-8B
# ... drive load at the endpoint ...
make emu-capture-status GPU_HOST=<node>
make emu-capture-down GPU_HOST=<node>     # flushes the trace
```

The trace lands in `/tmp/emu-trace/steps.jsonl` on the GPU host.
`.builders/emu-capture-sweep.sh` drives the load: a warmup, then rate
cells either side of saturation across two prompt shapes. Its rungs
are scaled to the device, which matters — on gfx1151 saturation is
~0.75 req/s for Qwen3-8B, so upstream's 1..32 req/s ladder would
saturate at every rung and fill one concurrency bucket.

Then drop the warmup, build the pack with LLM-Emu's own builder, and
reduce it into a pack wheel:

```bash
{ head -1 steps.jsonl; tail -n +<warmup_end> steps.jsonl; } > trimmed.jsonl
python3 -I .../build_serving_profile_filtered.py trimmed.jsonl raw.json \
    --gpu-model gfx1151 --model-name Qwen/Qwen3-8B
python3 -I docker/emu-profile-pack.py raw.json packs/gfx1151-Q8-Qwen3-8B.json \
    --gpu-model gfx1151 --gpu-name "AMD Radeon 8060S Graphics" \
    --measured --captured-with "..." --wheel-dir /tmp/pack-src
```

`--measured` is not cosmetic: without it the pack carries the warning
written for a relabelled one, telling every later reader its timings
are a placeholder from another device.

### The gfx1151 pack, and how well it replays

`docker/packs/gfx1151-Q8-Qwen3-8B.json` is the first pack here measured
rather than borrowed: Qwen3-8B on an AMD Radeon 8060S (gfx1151, 20 CU),
6,706 steps over eight load cells plus a prefill pass.

Replaying the same `vllm bench serve` cells through the emulator
against the real run that produced the pack:

| cell | real req/s | emulated | real tok/s | emulated | real TPOT | emulated |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 256/128 rate=0.5 | 0.45 | 0.45 | 57.28 | 57.30 | 74.3 ms | 77.2 ms |
| 256/128 rate=1.0 | 0.86 | 0.86 | 109.87 | 109.83 | 79.4 ms | 79.9 ms |
| 256/128 rate=inf | 3.60 | 3.60 | 460.41 | 460.83 | 99.5 ms | 99.4 ms |
| 1024/64 rate=0.5 | 0.47 | 0.47 | 30.13 | 30.13 | 78.4 ms | 87.0 ms |

Throughput matches to the reported precision. TPOT is within ~1% on
the decode-heavy shapes and ~11% on the prefill-heavy one, which is
where the pack is thinnest: 457 prefill samples against 6,248 decode.
A capture aimed at prefill fidelity should spend proportionally more
of its budget on short generations.

One caveat the numbers above hide. The emulator sized its KV cache at
524,752 tokens where the real run had 81,728, because it computes the
pool from the pack's `gpu_memory_bytes` and its own utilisation rather
than from what the device reported. It does not affect these cells,
which never approach either limit, but it would change admission
behaviour under enough concurrency. Replay with the same
`--gpu-memory-utilization` the capture used, and treat the KV figure
as unmodelled.

**What a sample is.** Not what upstream's tracer records. Upstream
times the whole engine step and describes it with the most recently
*scheduled* batch; vLLM 0.33 keeps a batch queue two deep, submitting
batch n+1 before it waits on batch n, so that would file every sample
under the wrong batch. This records the time the device spent on the
batch whose result was actually waited for:

```text
latency(n) = completion(n) - max(submit(n), completion(n-1))
```

which is the exact inverse of how the emulator replays a step. The
definition is written into the trace header, because a pack captured
this way is not measured the same way as upstream's.

**What contaminates one.** Anything else on the GPU during the run is
recorded as this card's latency, so stop other GPU clients first. When
the engine thread rather than the device sets the pace, that CPU time
is recorded as device time too. And a pack describes one model, one
image and one set of serving flags; replaying it under others is
extrapolation.

## Running It

```bash
docker run --rm -p 8000:8000 \
  snoc-strix.fold-leaffish.ts.net:8080/rocm-pytorch/vllm-emu:latest \
  serve Qwen/Qwen3-8B --host 0.0.0.0 --max-model-len 2048
```

No `--device`, no `/dev/kfd`, no `/dev/dri`. The image sets the
emulator environment itself:

| Variable | Default in the image | |
| --- | --- | --- |
| `VLLM_EMULATOR_ENABLE_ORACLE` | `1` | the master switch; unset, everything is inert and vLLM behaves normally |
| `VLLM_EMULATOR_PROFILE_PACK` | resolved from the installed pack wheel | the step latencies |
| `VLLM_EMULATOR_MOCK_CUDA` | `1` | stub `torch.cuda`, skip weight loading |
| `VLLM_EMULATOR_MODE` | `realtime` | `accelerated` resolves steps immediately for fast simulation |
| `VLLM_EMULATOR_MEMORY` | from the pack | override the emulated device's memory |
| `CUDA_VISIBLE_DEVICES` | `""` | belt and braces — no real device is reachable |

`make emu-test` is the six-check version of the same thing. Its last
two checks are the ones that matter: that no weights were loaded, and
that wall-clock tracked the latencies the oracle predicted. Everything
before them only proves the HTTP stack is alive, which it would be even
if the emulator had never attached.

[ci]: https://github.com/sbates130272/rocm-bake/blob/main/.github/workflows/emu.yml
[shim]: https://github.com/sbates130272/rocm-bake/tree/main/docker/vllm-emu-shim
