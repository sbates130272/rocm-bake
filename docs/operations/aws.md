# Building On AWS

AWS runs one workflow for this repository, on two schedules. Monday to
Saturday is the nightly: a CodeBuild machine builds every target for
one architecture, pushes the images to ECR, and shares a compiler cache
on S3 with nothing else. Sunday is [the weekly](#the-weekly-build): the
same build for every architecture, followed by publishing the wheels.
There is no rented fleet, and no instance to stop.

[CI runners](runners.md) covers the CodeBuild project itself — the
`runs-on` label, the webhook, the security boundary. This page is the
rest of the account, and what a night costs.

```bash
.builders/codebuild-setup.sh        # creates all of it, idempotently
```

## What The Account Holds

| | |
| --- | --- |
| CodeBuild project | One runner project, EC2 compute, privileged |
| ECR | 30 repositories — images plus their `*-cache` siblings |
| S3 | `rocm-bake-sccache-<account>`, 30-day object expiry |
| IAM | One service role, scoped to those two and nothing else |

Every repository carries a lifecycle policy that keeps the **three
newest untagged images**. The `*-cache` repositories hold BuildKit's
`mode=max` exports — every intermediate layer, not just the ones in
the final image — and the artifact repositories reuse mutable tags, so
in both cases each push orphans its predecessor and without a policy
they grow without bound.

A cache repository never expires a tag. An artifact repository also
keeps only its **newest tagged images, two generations of every
architecture** (ten with five architectures). A tag carries its
version, so a pin bump leaves the old tag behind, one per architecture
per bump; by 2026-12-07 `lmcache` held 16 tagged images back to v0.5.6.
Two generations is the current pin plus the one before it, for rolling
back by tag. Anything older has to be rebuilt; the wheels are not
affected, because they are published from GitHub releases.

Untagged, by count, and never a cache tag: all three parts are
load-bearing.

- **Untagged is what actually accumulates.** BuildKit only ever reads
  the tagged ref, so an orphaned cache manifest is dead weight from the
  moment it is created. Measured 2026-11-12: `pytorch-cache` held 16
  manifests, 14 of them untagged.
- **By count, not by age.** The policy here used to be `tagStatus: any,
  sinceImagePushed, 14 days`, which expires the live
  `latest-<arch>-nightly` tag along with the orphans. The
  has-main-moved gate already skips unchanged nights, so a quiet
  fortnight would have deleted the whole layer cache and left the next
  build silently cold.
- **Three, not one.** A run in flight may still be reading the
  generation it is about to replace, and one bad export should leave
  something to fall back to.

This matters more than it used to: billed ECR storage went from 264 GB
to 738 GB in the six days to 2026-11-11 — about +79 GB a day, a
$74/month run rate and climbing — and two cache repositories
(`atom-wheel-cache`, `torchvision-wheel-cache`, 347 GB between them)
had no policy at all, because they were added to the bake file after
`codebuild-setup.sh` was last run. Nothing re-applies these on its own;
re-run the script after adding a target.

The compiler cache is S3 because sccache speaks it natively and a
rented machine has no WebDAV endpoint to reach. `SCCACHE_BUCKET`
outranks `SCCACHE_WEBDAV_ENDPOINT` in the Dockerfiles, and an empty
bucket name is treated as unset — so the same bake file serves both
fleets, and the SNOC nodes keep nginx.

## The Weekly Build

`nightly.yml` has a second schedule, Sunday 02:17 UTC, that differs
from the other six nights in three ways.

- **Every architecture**, from the `WEEKLY_ARCHES` repository variable
  or, unset, `ARCHES` in the Makefile. `NIGHTLY_ARCHES` is not
  consulted; it is what keeps the nightly to one. The list decides
  which links of the chain run; an architecture not in it is skipped.
- **Whether or not `main` moved.** A build has inputs no commit of ours
  records — the image behind a base tag, the Ubuntu archive — and the
  nightly's gate would skip them for ever.
- **It publishes.** When every architecture has built, each one's
  wheels are fetched from ECR and published by `wheels-publish.yml`,
  one architecture at a time. Wheels identical to the last published
  build upload nothing; wheels that differ become a new release beside
  it. One architecture failing holds back all of them.

Run the same shape by hand with the `weekly` input of the workflow's
dispatch form. Turn it off with `NIGHTLY_ENABLED`, which gates both.

The architectures build **one at a time, as a chain of jobs** —
`nightly.yml` calls `nightly-build.yml` once per architecture, each
waiting on the one before it — because the account's quota is one
concurrent `xlarge` build (`L-04E5CA62`), and because of how a runner
is asked for.

A job's runner is a CodeBuild build that CodeBuild starts when GitHub
sends `workflow_job.queued` for that job, once. The account also
allows only **one build in the queue**, so with one running and one
queued every further request is refused with *"Cannot have more than 1
builds in queue for the account"*, and a refused request is not
retried. The first two four-architecture runs each announced all four
jobs in the same second, got two builds, and left the other two
architectures waiting for runners that never came — fifteen hours on
2026-11-22, until GitHub gave up and the report failed.

`strategy.max-parallel: 1` does not fix it, which the second run
proved: it limits how many legs *run*, not how many are *announced*.
`needs` is the only thing that delays the announcement, so the
architectures are separate jobs. `check-contracts.py` fails if that
chain and the Makefile's `ARCHES` disagree, since a chain cannot be
generated from the architecture list the way a matrix could.

Raising the quota to four would let the weekly finish in about an hour
rather than four, at the same cost, and the chain could become a
matrix again.

!!! note "It has run; its cost is not written down yet"
    The weekly of 2026-11-29 built all four architectures and
    published all four, as releases `wheels-10.2.0-<arch>-20261129`.
    Each architecture's cost should be a night's, from the table below
    — a few minutes when nothing moved, about a dollar for a version
    bump — but no weekly's bill has been read back into this page. The
    publish step runs on `small`, whose rate is still AWS's published
    figure rather than an invoiced one.

### How A Pin Moves

The weekly is the last step of a loop that is otherwise two clicks.

1. **Monday**, `version-check.yml` compares every pin in
   `rocm-bake.hcl` with upstream. What is behind goes in the tracking
   issue, as before, and `versioncheck.py --bump` then makes the edit
   and opens a pull request on the `chore/version-bump` branch.
2. **A person** reads CI on it, pushes whatever the new version needs,
   and merges. Once the branch has a commit that is not the bot's,
   later runs comment on the pull request and stop rebuilding it.
3. **Sunday**, the weekly builds `main` and publishes.
4. **Monday**, `wheels-probe.yml` resolves every published index.

`ROCM_VERSION`, `UCX_REF`, `SCCACHE_VERSION` and the BuildKit pin are
reported and never moved automatically; `BUMP_HOLD` in `versioncheck.py` says why for
each. `make version-bump` makes the same edit in a working tree.

Two settings decide how much of step 1 is automatic. Opening a pull
request with the workflow's own token needs *Allow GitHub Actions to
create and approve pull requests* (Settings → Actions → General). And
GitHub starts no workflow for anything that token does, so CI does not
run on such a pull request until it is closed and reopened. Setting a
`BUMP_PR_TOKEN` secret — a fine-grained token with contents and
pull-requests write on this repository — removes that step.

## What A Night Costs

The lane runs on `instance-size:xlarge` — 36 vCPU / 72 GiB / 256 GB at
**$0.0798** a build-minute, against 2xlarge's 72 / 144 / 824 at
$0.200. Every figure below that predates 2026-11-12 was measured on
2xlarge and is marked as such.

| Scenario | Cost | Basis |
| --- | --- | --- |
| warm, one arch | ~$2.70 | 34 min at the xlarge rate |
| warm, one arch (2xlarge) | $6.76 | measured 2026-11-12 |
| cold arch, first build | ~$4.34 | 54m24s gfx1151, xlarge rate |
| cold arch, first build (2xlarge) | $10.88 | measured 2026-11-12 |
| warm, four arches | ~$11 | 4× warm; arches are independent |

The schedule is **warm-only** and gated on `main` having moved, so a
quiet week bills nothing at all — 2026-11-08 and 11-09 both came to
$0.00. A cold run pushes nothing and deletes its own sccache prefix,
so it buys a measurement and nothing else: ask for it deliberately
with `-f run_cold=true`.

**ECR no longer rounds to nothing.** Billed storage reached 738 GB by
2026-11-11, about $74/month and growing ~79 GB a day, at which point it
exceeded CodeBuild on any day the gate skipped the build. See the
lifecycle section above; the rules that bound it landed 2026-11-12.

!!! note "The xlarge rate is invoice-confirmed; `small` is not"
    $0.0798/min was the Price List figure, and Cost Explorer for
    November to 2026-11-13 agrees to four places: $5.59 for 70.0
    minutes. It is in `VERIFIED` in `nightly.sh`, as 2xlarge is. The
    smaller sizes are still AWS's published figures, and `small` is
    what the publish step runs on, so the report prints
    `(rate unverified)` beside a cost computed from one of them.

!!! note "Credential lifetime is the thing to watch"
    CodeBuild vends temporary credentials, and `nightly.sh` snapshots
    them with no refresh. A session lapsing mid-build turns every cache
    operation into a 403 — silently, because `ignore-error=true` hides
    it and the preflight has already passed. It held across 67 minutes.
    If a cold run ever pushes past about two hours, watch the
    cache-error column.

## Why Not A Rented Fleet

The obvious alternative is to rebuild the SNOC fleet on EC2 — three
large builders and a services node, scheduled by `balance.sh`. It was
specified and not built, for a measurable reason.

`balance.sh` resolves the targets into nine waves. Using the per-target
figures in
[`target-costs`](https://github.com/sbates130272/rocm-bake/blob/main/.builders/target-costs),
the total work was 9089 s and the sum of the wave maxima 8835 s — a
parallelism headroom of roughly **1.03×**. The table has grown since,
to 11156 s with MORI, ATOM, torchvision and the two base images in it,
and the waves have not been re-derived. The chain runs
`pytorch-base` → `triton-wheel` → `pytorch-wheel` → `pytorch` → … →
`vllm-wheel` → `vllm`, with two 2336 s targets in the middle of it. A
second builder buys almost nothing, and three idle instances cost the
same whether they build or not.

Fanning targets out also costs. On one machine `pytorch`'s inputs are
already in the local BuildKit store when it starts; across machines
that edge becomes a registry pull, and the cache rows in `target-costs`
total ~21 GB per run.

So the axis is **architecture**, not target. `gfx950`, `gfx1201`,
`gfx1151` and `gfx1250` share no edges and no ordering, which is where splitting
the work actually buys something — and a CodeBuild job per architecture
gets it without owning an instance.

!!! note "Two caveats on those numbers"
    They are measured on `snoc-think` (32 cores), not on CodeBuild —
    absolute times differ, the shape does not. And `pytorch-wheel` and
    `pytorch` are both recorded at 2336 s, as are `vllm-wheel` and
    `vllm` at 1409 s, which looks like one compile attributed to two
    target names. If so the true critical path is shorter than 8835 s
    and the graph is *more* serial, not less.

## Why Lambda Is Not The Builder

A fleet that only exists while CI runs is the obvious next thought, and
the obvious implementation — a Lambda that runs the job — does not
work. Every limit is breached by a wide margin:

| Lambda limit | | A `pytorch-wheel` build |
| --- | --- | --- |
| 900 s per invocation | vs | hours |
| 10,240 MB memory | vs | 4 GiB per core across 48+ cores |
| 10,240 MB `/tmp` | vs | tens of GB of sources and objects |
| no Docker daemon | vs | BuildKit needs one |

The 15-minute ceiling cannot be raised by request. Lambda Managed
Instances reach 90 minutes for asynchronous invocations, still an order
of magnitude short, and the memory, storage and daemon problems remain.
Persistent storage does not rescue it either: Lambda can mount EFS, but
storage was never the binding constraint.

Two things that sound like escapes and are not: Lambda *layers* are not
Docker layers (five maximum, 250 MB unzipped), and Lambda's
container-image support means Lambda *running* an image, not *building*
one.

CodeBuild's own **Lambda compute mode** inherits all of it — AWS
documents it as supporting no Docker builds or runs, no privileged
mode, no caching and nothing over 15 minutes. The nightly needs EC2
compute mode.
