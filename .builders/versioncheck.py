#!/usr/bin/env python3
"""versioncheck.py - what upstream released, what we published, what we pin.

rocm-bake.hcl is the single source for every version a build reads, and
nothing told you when one of those pins went stale. The weekly workflow
watched two of the thirteen; the other eleven - AITER, NIXL, UCX, vLLM,
CuPy, LMCache, Triton, Rust, sccache - were unwatched. And the two it
did watch it compared wrong: it reduced the ROCm tag to "10.1" and
compared that against the bake default "10.1.0-full", so it reported
drift every single week regardless of the truth.

Three jobs, deliberately not entangled:

  report   (default, --markdown)
      Per component: the latest upstream release, the versions we have
      wheels published for in Zot, and the default in rocm-bake.hcl.
      Needs api.github.com through the proxy and the tailnet for the
      registry, so it runs on the fleet. Never writes a file.

  scrub    (--scrub, --scrub-check)
      Regenerates the marker blocks in README.md,
      docs/reference/bake-variables.md and
      docs/reference/build-targets.md from rocm-bake.hcl alone. No
      network at all, which is what lets it gate every pull request
      in lint.yml - where the report could not run.

  bump     (--bump)
      Writes what the report found into rocm-bake.hcl: every pin that
      is behind its upstream is moved to it, then the tables are
      scrubbed. The weekly workflow turns the result into a pull
      request. It proposes; nothing here knows whether the new set
      builds, which is what the review and the next build are for.

A lookup that fails is a "?" in its row, never a crash. The ROCm org
rejects classic personal access tokens, hub.docker.com fails TLS
through the corporate proxy, and the registry is a tailnet name a
GitHub runner cannot resolve. Any one of those turning the weekly
report red would mean the report gets switched off.

Exit codes: 0 ok, 1 scrub drift (--scrub-check), 2 usage error.

Usage: .builders/versioncheck.py [--markdown] [--no-zot]
                                 [--registry HOST] [--namespace NS]
       .builders/versioncheck.py --scrub | --scrub-check
       .builders/versioncheck.py --bump
"""

import argparse
import base64
import contextlib
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# parse_tag only, and not wheelhouse.fetch beside it. The regex that
# splits a published tag into (version, rocm, arch, build) is the one
# thing here that would genuinely drift if copied - it has already
# grown two special cases, for triton's missing arch and for the older
# triton tags that carry no version at all. fetch() is three lines and
# assumes no_proxy covers the tailnet, which is true under make and not
# true when this script is run directly, so this file does its own.
#
# The contract this import relies on: wheelhouse.py is stdlib-only and
# has no module-level side effects - everything is under its
# `if __name__ == "__main__"`. Keep it that way, or a stray print
# lands in the middle of this table.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import wheelhouse  # noqa: E402

# The tailnet must never traverse the corporate proxy, and neither must
# hub.docker.com: ZScaler's MITM certificate is not in this trust store,
# so a proxied call there dies with "unable to get local issuer
# certificate" before it sends a byte. Bypassing is right for both -
# one is a private network the proxy cannot reach, the other is a
# public host the proxy has no business inspecting.
DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))

# Releases whose tags are strictly vX.Y.Z and nothing else.
#
# Needed because `prerelease: false` is not evidence. LMCache publishes
# v0.5.7rc2-rocm, v0.5.7rc2-cu129, v0.5.7rc2-xpu and five more per
# release candidate, every one of them flagged as a full release;
# /releases/latest happens to return v0.5.6 today only because of how
# the underlying tags are dated. AITER does the same with v0.1.24.post1.
# Without this filter the next RC reports us "behind" a tag we must not
# build.
# A post-release is part of this shape, deliberately. The strict filter
# below exists to drop release *candidates* from repos that do not flag
# them honestly; PEP 440 puts .postN strictly AFTER the base version, so
# excluding it discards the newest real release rather than a prerelease.
# ROCm/aiter is the case that proved it: its releases run
# v0.1.28.post1, v0.1.27, v0.1.26 ..., and without the suffix here the
# "upstream latest" came back v0.1.27 -- older than our own pin, which
# reads as us being ahead of upstream.
SEMVER = r"^v[0-9]+\\.[0-9]+\\.[0-9]+(\\.post[0-9]+)?$"

# The same shape for Python's re rather than jq's test(). The doubled
# backslashes above survive the trip through a jq program string; here
# they would mean "a literal backslash, then any character".
SEMVER_RE = re.compile(r"^v[0-9]+\.[0-9]+\.[0-9]+(\.post[0-9]+)?$")

# One row per thing we pin, in rocm-bake.hcl declaration order, which
# is also roughly build order. This is the only place a component is
# named.
#
# `source` names the lookup, not the project. TRITON_* and
# RUST_VERSION are pinned *by* pytorch and vllm respectively, and
# asking triton-lang or rust-lang directly is the wrong question:
# triton-lang's latest is v3.9.0 and rust-lang's is past 1.99, and
# bumping to either independently would build a stack whose compiler
# disagrees with the torch it compiles for. rocm-bake.hcl:80 and :250
# say so in prose; this encodes it. Verified: pytorch v2.14.1 pins
# triton 3.8.0 at 675c5987, and vllm v0.33.0 pins rust 1.95 - exactly
# our three defaults.
COMPONENTS = [
    dict(name="PyTorch", var="PYTORCH_VERSION", readme=True,
         source=("gh", "pytorch/pytorch"), norm="strip_v",
         wheel_repo="pytorch-wheel", label="pytorch/pytorch",
         url="https://github.com/pytorch/pytorch"),
    dict(name="ROCm", var="ROCM_VERSION", readme=True,
         source=("hub", "rocm/dev-ubuntu-26.04"), norm="verbatim",
         wheel_repo=None, label="rocm/dev-ubuntu-26.04",
         url="https://hub.docker.com/r/rocm/dev-ubuntu-26.04"),
    # No `source`: the version is not chosen against an upstream release
    # but by what the ROCm base image's Ubuntu archive carries, which is
    # why version-check reports it as "the base image decides" rather
    # than comparing it to anything. The link is the language's own
    # home, for reference only — bumping PYTHON_VERSION past what the
    # base image can apt-install fails regardless of what python.org has
    # released.
    dict(name="Python", var="PYTHON_VERSION", readme=True,
         source=("none", None), norm="verbatim", wheel_repo=None,
         label="python.org", url="https://www.python.org/"),
    dict(name="Triton", var="TRITON_VERSION", readme=True,
         source=("pin", ("pytorch/pytorch", ".ci/docker/triton_version.txt",
                         "PYTORCH_VERSION", "v{}", "text")),
         norm="verbatim", wheel_repo="triton-wheel",
         label="triton-lang/triton",
         url="https://github.com/triton-lang/triton"),
    dict(name="Triton commit", var="TRITON_REF", readme=False,
         source=("pin", ("pytorch/pytorch",
                         ".ci/docker/ci_commit_pins/triton.txt",
                         "PYTORCH_VERSION", "v{}", "text")),
         norm="verbatim", wheel_repo=None, label=None, url=None),
    # tag_var: aiter-wheel's tag is
    # aiter-wheel:${PYTORCH_VERSION}-${ROCM_VERSION}-${ARCH_TAG}
    # (rocm-bake.hcl:678), so the version component of a published
    # AITER tag is the *torch* version and says nothing about which
    # AITER_REF built it. Reporting it in the published column read as
    # "we have AITER 2.14.1", which is not a thing. Declared rather
    # than silently dropped: the column stays honest and the oddity
    # stays visible.
    dict(name="AITER", var="AITER_REF", readme=True,
         source=("gh", "ROCm/aiter"), norm="verbatim",
         wheel_repo="aiter-wheel", tag_var="PYTORCH_VERSION",
         label="ROCm/aiter",
         url="https://github.com/ROCm/aiter"),
    dict(name="torchvision", var="TORCHVISION_REF", readme=True,
         source=("gh", "pytorch/vision"), norm="verbatim",
         wheel_repo="torchvision-wheel", label="pytorch/vision",
         url="https://github.com/pytorch/vision"),
    # ATOM. Note the upstream repo is private to the ROCm org as far as
    # an unauthenticated token is concerned, so the `gh` probe here will
    # report "unknown" rather than a latest tag unless the runner's
    # token can see it. Declared anyway: the pinned column is still
    # worth publishing, and a blank upstream column is honest about
    # what we could not check.
    dict(name="ATOM", var="ATOM_REF", readme=True,
         source=("gh", "ROCm/ATOM"), norm="verbatim",
         wheel_repo="atom-wheel", label="ROCm/ATOM",
         url="https://github.com/ROCm/ATOM"),
    dict(name="NIXL", var="NIXL_REF", readme=True,
         source=("gh", "ai-dynamo/nixl"), norm="verbatim",
         wheel_repo="nixl-wheel", label="ai-dynamo/nixl",
         url="https://github.com/ai-dynamo/nixl"),
    dict(name="UCX", var="UCX_REF", readme=True,
         source=("gh", "openucx/ucx"), norm="verbatim",
         wheel_repo=None, label="openucx/ucx",
         url="https://github.com/openucx/ucx"),
    dict(name="vLLM", var="VLLM_REF", readme=True,
         source=("gh", "vllm-project/vllm"), norm="verbatim",
         wheel_repo="vllm-wheel", label="vllm-project/vllm",
         url="https://github.com/vllm-project/vllm"),
    # LLM-Emu, the emulator behind the arch-free lane.
    #
    # source=("none", None) because there is nothing to compare
    # against: upstream publishes no tags and no releases, so
    # LLM_EMU_REF is a full SHA of main and "behind upstream" is not a
    # question gh_latest can answer. A ("gh", ...) probe here would
    # report "unknown" on every run and teach the reader to ignore the
    # column.
    #
    # wheel_repo=None: vllm-emu-wheel is deliberately outside
    # WHEEL_REPOS — it is published under its own pseudo-arch index
    # rather than the per-arch ones — and check-contracts.py asserts
    # this list and that one agree.
    dict(name="LLM-Emu", var="LLM_EMU_REF", readme=True,
         source=("none", None), norm="verbatim", wheel_repo=None,
         label="AKafakA/llm-emu",
         url="https://github.com/AKafakA/llm-emu"),
    dict(name="CuPy", var="CUPY_REF", readme=True,
         source=("gh", "cupy/cupy"), norm="verbatim",
         wheel_repo="cupy-wheel", label="cupy/cupy",
         url="https://github.com/cupy/cupy"),
    # MORI. Its tags carry upstream's own .post suffix (v1.2.3.post1),
    # which is a valid PEP 440 version and not semver — so norm stays
    # "verbatim" and the repo is deliberately out of
    # STRICT_SEMVER_REPOS, whose filter would drop every .post tag and
    # report us ahead of a release that does not exist.
    dict(name="MORI", var="MORI_REF", readme=True,
         source=("gh", "ROCm/mori"), norm="verbatim",
         wheel_repo="mori-wheel", label="ROCm/mori",
         url="https://github.com/ROCm/mori"),
    dict(name="LMCache", var="LMCACHE_REF", readme=True,
         source=("gh", "LMCache/LMCache"), norm="verbatim",
         wheel_repo="lmcache-wheel", label="LMCache/LMCache",
         url="https://github.com/LMCache/LMCache"),
    dict(name="Rust", var="RUST_VERSION", readme=False,
         source=("pin", ("vllm-project/vllm", "rust-toolchain.toml",
                         "VLLM_REF", "{}", "toml_channel")),
         norm="verbatim", wheel_repo=None, label=None, url=None),
    dict(name="sccache", var="SCCACHE_VERSION", readme=False,
         source=("gh", "mozilla/sccache"), norm="strip_v",
         wheel_repo=None, label="mozilla/sccache",
         url="https://github.com/mozilla/sccache"),
    # Not a build input: the buildkit daemon that runs the build, set
    # on the builder at create time. Its pin lives in builder-create.sh
    # and nightly.sh rather than rocm-bake.hcl, so it is resolved by
    # shell_pins() instead of bake_defaults(). readme=False and out of
    # BAKE_TABLE_VARS for the same reason -- it is not a bake variable
    # and must not appear in that generated table.
    dict(name="BuildKit", var="BUILDKIT_VERSION", readme=False,
         source=("gh", "moby/buildkit"), norm="verbatim",
         wheel_repo=None, label="moby/buildkit",
         url="https://github.com/moby/buildkit"),
]

# Repos whose releases need the strict filter above rather than
# /releases/latest.
STRICT_SEMVER_REPOS = {"LMCache/LMCache", "ROCm/aiter"}

# Repos that publish the real version as the release *name* while
# tag_name still points at the last release candidate. vLLM's v0.33.0
# release carries tag_name "v0.33.0rc3"; the plain v0.33.0 tag exists in
# the repo and is what VLLM_REF resolves. Reading tag_name here reports
# us permanently "behind" a tag we deliberately did not pin, and tells
# the reader to bump to an rc.
#
# The strict filter above cannot do this job: it drops the whole release
# for failing the shape test and falls back to the previous one, which
# says we are ahead of upstream instead. So the name is used only when
# it has the vX.Y.Z shape *and* a tag by that name really exists - a
# name that is prose, or a release whose tag was never pushed, falls
# back to tag_name rather than proposing a ref that cannot be cloned.
RELEASE_NAME_REPOS = {"vllm-project/vllm"}

# Rows where "behind upstream" is the intended state, with the reason.
# Same shape and same purpose as check-defaults.py's ALLOWED: adding
# one is a deliberate act visible in review, which is why it lives here
# rather than in a cleverer comparison.
PINNED = {
    "TRITON_REF": "a sha pytorch pins",
    "PYTHON_VERSION": "the base image decides",
    "UCX_REF": "bumped with NIXL_REF",
    # Upstream publishes no tags and no releases at all, so there is
    # nothing for gh_latest to compare against and the row would sit at
    # "?" for ever — in the one list this report prints to catch a
    # lookup that has silently stopped working. Declared here instead,
    # so the list keeps meaning what it says. Bumping it means reading
    # AKafakA/llm-emu's commit log and choosing a SHA.
    "LLM_EMU_REF": "upstream publishes no tags",
}

# Pins --bump reports and does not move, with the reason. Everything
# else that is behind gets written.
#
# The test for belonging here is whether moving the pin is a decision
# rather than an edit. A new vLLM tag is an edit: one line, and the
# build says whether it worked. These are not.
BUMP_HOLD = {
    "ROCM_VERSION": "a new ROCm changes the base image and every "
                    "wheel's ABI, and may drop an architecture; it also "
                    "starts a new wheel index",
    "UCX_REF": "moved by hand together with NIXL_REF, to the UCX that "
               "NIXL release was tested against",
    "BUILDKIT_VERSION": "pinned by digest in builder-create.sh and "
                        "nightly.sh, which a version alone cannot rewrite",
    # Added after PR #62 moved it unaccompanied: five Dockerfiles carry
    # ARG SCCACHE_SHA256 for the tarball that version names, bake does
    # not pass it and version-scrub does not regenerate it, so a bumped
    # version alone fails every ADD --checksum on mismatch. The hash is
    # published beside the asset as a .sha256 file; check-contracts.py
    # asserts the five agree once they are moved.
    "SCCACHE_VERSION": "the tarball's sha256 is pinned in five "
                       "Dockerfiles, which a version alone cannot rewrite",
}

# Pins that do not live in rocm-bake.hcl.
#
# bake_defaults() reads that file and nothing else, which is right for
# every component that is a build input. The buildkit image is not one:
# it is the daemon that runs the build, set on the builder at create
# time, so it lives in the two scripts that create builders rather than
# in the bake file.
#
# It is still a pin against an upstream release, and the reason to
# watch it is the reason it exists. v0.34.2 and earlier carry
# moby/buildkit#6418 -- with several cache-from manifests describing
# one stage only the importer that answers first stays queryable --
# which cost a measured 14 of 41 build steps CACHED against 38 of 41
# after pinning v0.35.0. A pin nothing watches is a pin that rots back
# to a broken default, so it gets a row.
#
# One file is read, not both: check-contracts.py already asserts that
# nightly.sh and builder-create.sh name the same image, so reading
# either answers for both.
SHELL_PINS = {
    "BUILDKIT_VERSION": (
        ".builders/builder-create.sh",
        re.compile(r'BUILDKIT_IMAGE="\$\{BUILDKIT_IMAGE:-[^:]+:([^@"}]+)'),
    ),
}


def shell_pins():
    """{var: version} for the pins that live in shell, not the bake file."""
    out = {}
    for var, (path, pattern) in SHELL_PINS.items():
        try:
            m = pattern.search((ROOT / path).read_text())
        except OSError:
            continue
        if m:
            out[var] = m.group(1)
    return out


# Rows whose Default cell in the docs says more than the bare value.
# The alternative is a generator that strips the explanation off a
# variable whose empty default is the entire point.
BAKE_NOTES = {"GIT_REF": '`""` - a specific PyTorch ref to build'}

# The order of docs/reference/bake-variables.md's version table. Not
# COMPONENTS: GIT_REF has no upstream so it is not a component, and
# SCCACHE_VERSION lives in that page's Compiler cache table instead -
# a marker block around one cell of an unrelated table would be worse
# than the staleness it removes.
NOT_BAKE_VARS = {"SCCACHE_VERSION", "BUILDKIT_VERSION"}
BAKE_TABLE_VARS = [c["var"] for c in COMPONENTS
                   if c["var"] not in NOT_BAKE_VARS] + ["GIT_REF"]

# Where the generated blocks live. Keyed by marker name rather than by
# filename so the same generator can be pointed at a moved file.
SCRUB_TARGETS = [
    ("README.md", "VERSIONS"),
    ("docs/reference/bake-variables.md", "BAKE_VERSIONS"),
    ("docs/reference/build-targets.md", "BUILD_TARGETS"),
    ("docs/reference/build-targets.md", "BUILD_TAGS"),
    ("docs/reference/build-targets.md", "BUILD_GROUPS"),
    ("docs/reference/build-targets.md", "BUILD_DOCKERFILES"),
    ("docs/reference/build-targets.md", "BUILD_LIFECYCLE"),
]


# ─── rocm-bake.hcl ────────────────────────────────────────────────

VAR_RE = re.compile(
    r'^variable\s+"(?P<name>[A-Za-z0-9_]+)"\s*\{(?P<body>.*?)^\}',
    re.M | re.S)
VAR_ONELINE_RE = re.compile(
    r'^variable\s+"(?P<name>[A-Za-z0-9_]+)"\s*\{(?P<body>[^\n}]*)\}', re.M)
DEF_RE = re.compile(r'default\s*=\s*"(?P<value>[^"]*)"')


def bake_defaults():
    """Every `variable "X" { ... default = "v" }` in rocm-bake.hcl.

    A block-then-default parse rather than a copy of the Makefile's awk
    (Makefile:21-26). That pass is constrained to POSIX awk and to a
    word list that cannot carry a space; neither constraint applies
    here, and the single-line `variable "X" { default = "" }` form the
    SDE_* block uses needs its own pattern either way.

    This is the third parser of this file and not the fourth: the
    grep|grep|sed in version-check.yml goes away with it.
    check-defaults.py keeps its own because it answers a different
    question - which names exist, for the Makefile cross-check.
    """
    text = (ROOT / "rocm-bake.hcl").read_text()
    out = {}
    for pattern in (VAR_ONELINE_RE, VAR_RE):
        for m in pattern.finditer(text):
            if m.group("name") in out:
                continue
            d = DEF_RE.search(m.group("body"))
            if d:
                out[m.group("name")] = d.group("value")
    return out


TARGET_RE = re.compile(
    r'^target\s+"(?P<name>[A-Za-z0-9_-]+)"\s*\{(?P<body>.*?)^\}',
    re.M | re.S)
GROUP_RE = re.compile(
    r'^group\s+"(?P<name>[A-Za-z0-9_-]+)"\s*\{(?P<body>.*?)^\}',
    re.M | re.S)
# The first element of a target's `tags`, which is always the versioned
# one: a string literal, or the name of a top-level value such as
# PUB_SRC.
FIRST_TAG_RE = re.compile(
    r'^\s*tags\s*=\s*(?:compact\()?\[\s*'
    r'(?P<first>"[^"\n]*"|[A-Za-z_][A-Za-z0-9_]*)', re.M)
# `${X != "" ? "a" : "b"}`, the one conditional a tag carries.
TAG_COND_RE = re.compile(
    r'\$\{(\w+) != "" \? "((?:[^"$]|\$\{\w+\})*)" : "([^"]*)"\}')
TAG_PREFIX = "${REGISTRY}/${REGISTRY_NAME}/"
ARCH_TAG_LINE = 'ARCH_TAG = replace(PYTORCH_ROCM_ARCH, ";", "_")'


def bake_tags(defaults):
    """[(target, repository, tag template)] in declaration order.

    The template keeps its ${VAR} references; only a conditional is
    folded, against the defaults, so pytorch-src reads as it is tagged
    when GIT_REF is empty.

    Regexes over the file rather than `docker buildx bake --print`,
    which would be exact: the scrub gates every pull request from a
    job with no Docker, and that is worth more than the generality. So
    anything this cannot read is an error, not a guess - a tag written
    in a shape these patterns do not know stops the scrub and says so.

    A target with no `tags` is one that is only inherited from.
    """
    text = (ROOT / "rocm-bake.hcl").read_text()
    out = []
    for m in TARGET_RE.finditer(text):
        name = m.group("name")
        t = FIRST_TAG_RE.search(m.group("body"))
        if not t:
            continue
        ref = t.group("first")
        if ref.startswith('"'):
            ref = ref[1:-1]
        else:
            named = re.search(r'^%s\s*=\s*"(.*)"\s*$' % re.escape(ref),
                              text, re.M)
            if not named:
                raise ValueError("target %s: tags name %s, which is not a "
                                 "top-level string in rocm-bake.hcl"
                                 % (name, ref))
            ref = named.group(1)
        if not ref.startswith(TAG_PREFIX):
            raise ValueError("target %s: first tag %r does not start with "
                             "%s" % (name, ref, TAG_PREFIX))
        ref = TAG_COND_RE.sub(
            lambda c: c.group(2) if defaults.get(c.group(1)) else c.group(3),
            ref[len(TAG_PREFIX):])
        repo, sep, tag = ref.partition(":")
        if not sep or '"' in tag:
            raise ValueError("target %s: cannot read a tag out of %r"
                             % (name, ref))
        out.append((name, repo, tag))
    if not out:
        raise ValueError("no target with tags found in rocm-bake.hcl")
    return out


def bake_groups():
    """[(group, [members])] in declaration order."""
    text = (ROOT / "rocm-bake.hcl").read_text()
    out = []
    for m in GROUP_RE.finditer(text):
        body = re.search(r'targets\s*=\s*\[(.*?)\]', m.group("body"), re.S)
        if not body:
            raise ValueError("group %s: no targets list" % m.group("name"))
        out.append((m.group("name"),
                    re.findall(r'"([A-Za-z0-9_-]+)"', body.group(1))))
    if not out:
        raise ValueError("no group found in rocm-bake.hcl")
    return out


INHERITS_RE = re.compile(r'^\s*inherits\s*=\s*\[([^\]]*)\]', re.M)
DOCKERFILE_RE = re.compile(r'^\s*dockerfile\s*=\s*"([^"]+)"', re.M)
# A named context that is another target.
TARGET_REF_RE = re.compile(r'"target:([A-Za-z0-9_-]+)"')
# The image rocm-runtime is pruned from, in its Docker Hub spelling.
SDK_IMAGE_RE = re.compile(
    r'^\s*SDK_IMAGE\s*=\s*DOCKERHUB == "" \? "([^"]+)"', re.M)


def bake_lineage():
    """{target: [its own body, then each one it inherits, nearest first]}.

    bake merges a target over what it inherits: a scalar such as
    `dockerfile` comes from the nearest body that sets one, and a map
    such as `contexts` is the union of them all. Verified against
    `bake --print` for every target on 2026-12-17.

    Single inheritance only, which is all rocm-bake.hcl uses. A second
    parent brings in bake's ordering rule between parents, so it is
    refused here rather than guessed at.
    """
    text = (ROOT / "rocm-bake.hcl").read_text()
    bodies = {m.group("name"): m.group("body")
              for m in TARGET_RE.finditer(text)}
    out = {}
    for name in bodies:
        chain, seen, at = [], set(), name
        while at is not None:
            if at not in bodies or at in seen:
                raise ValueError("target %s: cannot follow inherits "
                                 "through %s" % (name, at))
            seen.add(at)
            chain.append(bodies[at])
            m = INHERITS_RE.search(bodies[at])
            parents = (re.findall(r'"([A-Za-z0-9_-]+)"', m.group(1))
                       if m else [])
            if len(parents) > 1:
                raise ValueError("target %s inherits from %d targets; "
                                 "bake_lineage() reads one"
                                 % (at, len(parents)))
            at = parents[0] if parents else None
        out[name] = chain
    return out


def bake_dockerfiles(defaults):
    """[(dockerfile, [targets built from it])] in declaration order."""
    lineage = bake_lineage()
    out = {}
    for target, _repo, _tag in bake_tags(defaults):
        found = None
        for body in lineage[target]:
            found = DOCKERFILE_RE.search(body)
            if found:
                break
        if not found:
            raise ValueError("target %s: no dockerfile, its own or "
                             "inherited" % target)
        out.setdefault(found.group(1), []).append(target)
    return list(out.items())


def bake_edges():
    """{target: the targets it takes as named contexts}.

    Comment lines go first: several of them quote the "target:x"
    syntax they are explaining.
    """
    out = {}
    for name, chain in bake_lineage().items():
        code = "\n".join(line for body in chain
                         for line in body.splitlines()
                         if not line.lstrip().startswith("#"))
        out[name] = set(TARGET_REF_RE.findall(code))
    return out


def fill(what, template, values):
    """`template` with every ${VAR} replaced, or ValueError."""
    missing = [v for v in re.findall(r"\$\{(\w+)\}", template)
               if not values.get(v)]
    if missing or "${" in re.sub(r"\$\{\w+\}", "", template):
        raise ValueError("%s: cannot resolve %r from the defaults (%s)"
                         % (what, template, ", ".join(missing) or "shape"))
    return re.sub(r"\$\{(\w+)\}", lambda v: values[v.group(1)], template)


# ─── transports ───────────────────────────────────────────────────

CLASSIC_PAT = "personal access token (classic)"


def _apply_jq(obj, jq):
    """The subset of --jq this file actually uses: one top-level field.

    gh evaluates --jq server-side; the anonymous path has to do it here.
    Every call site passes `.tag_name`, `.name`, `.ref` or `.content`,
    so rather than depend on jq being installed or reimplement it, this
    handles exactly that shape and refuses anything else. A new call
    site with a real jq program gets a clear error instead of a wrong
    answer.
    """
    key = jq.strip()
    if not re.fullmatch(r"\.[A-Za-z_][A-Za-z0-9_]*", key):
        return None, f"anonymous fallback cannot evaluate jq {jq!r}"
    if not isinstance(obj, dict):
        return None, "anonymous fallback: response is not an object"
    value = obj.get(key[1:])
    if value is None:
        return None, f"anonymous fallback: no field {key}"
    return str(value), None


def _anon_api(path):
    """GET api.github.com with no credentials. See gh_api for when.

    Explicit User-Agent because GitHub rejects requests without one.
    urllib picks the proxy up from the environment, which is how this
    reaches the internet from here at all.
    """
    url = f"https://api.github.com/{path.lstrip('/')}"
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "rocm-bake-versioncheck",
    })
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode()), None
    except urllib.error.HTTPError as exc:
        # 403 here is the shared anonymous budget, which is worth saying
        # plainly: the row is not wrong, the address is out of requests.
        if exc.code == 403:
            return None, "anonymous rate limit spent (60/hour, shared)"
        return None, f"anonymous HTTP {exc.code}"
    except Exception as exc:
        return None, f"anonymous request failed: {exc}"


def gh_api(path, jq=None, pick=None):
    """`gh api <path>` -> parsed JSON (or the raw --jq string), or None.

    gh first, because it carries a token and 5000 requests an hour.

    Three attempts, each for a different refusal.

    1. gh as configured.

    2. gh with $GITHUB_TOKEN and $GH_TOKEN dropped. That is for the ROCm
       org, which refuses classic PATs outright:

           `ROCm` forbids access via a personal access token (classic).

       gh prefers $GITHUB_TOKEN over hosts.yml, so `gh auth switch` does
       not help - the variable has to leave the child environment, which
       drops gh back to its configured account. Detected from the
       message rather than hardcoded per repo, because the policy is the
       org's to change, and because a GitHub runner has no hosts.yml:
       there the Actions token is an App installation token, which the
       policy accepts, and neither retry fires.

    3. An unauthenticated HTTPS GET. This is the one that actually
       answers for ROCm, because the org's policy is about *classic
       PATs*, not about anonymous reads of a public repository - and
       falling back to hosts.yml in step 2 only finds another classic
       PAT, so it hits the same wall.

       This used to say a tokenless call "would never once succeed",
       on the grounds that the 60/hour anonymous budget is keyed on the
       corporate NAT and already spent. Measured 2026-11-05 from that
       network: ROCm/aiter and ROCm/ATOM both returned 200, with 58 of
       60 remaining. The claim was wrong, and it was costing two rows on
       every run.

       It is still a 60/hour budget shared with everyone behind the same
       address, so this stays last and is used only for what the
       authenticated attempts could not get. A handful of rows per run
       fits; it is not a path to move everything onto.
    """
    cmd = ["gh", "api", path]
    if jq:
        cmd += ["--jq", jq]
    for drop_token in (False, True):
        env = dict(os.environ)
        if drop_token:
            env.pop("GITHUB_TOKEN", None)
            env.pop("GH_TOKEN", None)
        try:
            p = subprocess.run(cmd, capture_output=True, text=True,
                               timeout=30, env=env)
        except (OSError, subprocess.SubprocessError) as exc:
            return None, str(exc)
        if p.returncode == 0:
            body = p.stdout.strip()
            if not body:
                return None, "empty response"
            if jq:
                return body, None
            try:
                return json.loads(body), None
            except ValueError as exc:
                return None, str(exc)
        if CLASSIC_PAT not in p.stderr and not drop_token:
            break

    # Attempt 3: anonymous. Only worth trying for the refusal it fixes,
    # so the budget is not spent on rows that failed for another reason.
    if CLASSIC_PAT in p.stderr:
        body, err = _anon_api(path)
        if body is not None:
            # `pick` is how a caller whose --jq is a real program says
            # what that program means in Python. Without one, only the
            # single-field subset _apply_jq handles is available.
            if pick is not None:
                try:
                    value = pick(body)
                except Exception as exc:
                    return None, f"anonymous fallback: {exc}"
                if value is None:
                    return None, "anonymous fallback: no match"
                return str(value), None
            if jq:
                return _apply_jq(body, jq)
            return body, None
        if err:
            return None, err

    detail = (p.stderr or p.stdout).strip().splitlines()
    return None, detail[0] if detail else "gh api failed"


def gh_latest(repo):
    """The newest real release tag of a GitHub repo, or None.

    /releases/latest, never /tags: the tags endpoint lists in creation
    order and pytorch/pytorch's first page is CI bookmarks -
    viable/strict/1793287369 and friends. /releases/latest already
    excludes drafts and prereleases, which covers CuPy's rc tags and
    UCX's -rc2 tags because those repos flag them honestly.

    The repos in STRICT_SEMVER_REPOS do not flag them honestly, so they
    get the full list and a shape filter instead. The repos in
    RELEASE_NAME_REPOS flag them honestly but tag them as the rc, so
    they get the release name, confirmed against the tag list.
    """
    if repo in STRICT_SEMVER_REPOS:
        jq = ('[.[]|select(.prerelease==false and .draft==false)'
              '|.tag_name|select(test("%s"))][0]' % SEMVER)

        def pick(releases):
            """The same filter as the jq above, for the anonymous path.

            Spelled out rather than shelling to jq: this runs only when
            the authenticated attempts were refused, and adding a jq
            binary as a hard dependency of a fallback would be a poor
            trade. Kept beside the program it mirrors so the two cannot
            drift unnoticed.
            """
            for rel in releases or []:
                if rel.get("prerelease") or rel.get("draft"):
                    continue
                tag = rel.get("tag_name") or ""
                if SEMVER_RE.match(tag):
                    return tag
            return None

        return gh_api("repos/%s/releases?per_page=100" % repo, jq, pick=pick)

    tag, err = gh_api("repos/%s/releases/latest" % repo, ".tag_name")
    if repo not in RELEASE_NAME_REPOS or err is not None or tag is None:
        return tag, err
    if SEMVER_RE.match(tag):
        return tag, None

    name, name_err = gh_api("repos/%s/releases/latest" % repo, ".name")
    if name_err is not None or not name or not SEMVER_RE.match(name):
        return tag, None
    ref, ref_err = gh_api("repos/%s/git/refs/tags/%s" % (repo, name), ".ref")
    if ref_err is not None or not ref:
        return tag, None
    return name, None


def gh_file(repo, path, ref):
    """A text file from a repo at a ref, decoded, or None.

    The contents API base64-encodes, and --jq .content hands back that
    encoding rather than the file.
    """
    url = "repos/%s/contents/%s?ref=%s" % (repo, path, ref)
    raw, err = gh_api(url, ".content")
    if raw is None:
        return None, err
    try:
        return base64.b64decode(raw).decode().strip(), None
    except (ValueError, UnicodeDecodeError) as exc:
        return None, str(exc)


def hub_latest(image, flavour):
    """The newest tag of a Docker Hub image carrying `flavour`.

    ROCM_VERSION *is* a docker tag - "10.1.0-full", where "-full" is an
    image flavour that appears in no git tag anywhere. That is why the
    ROCm/ROCm releases feed is the wrong source and why the old
    workflow, which reduced it to "10.1", reported drift every week.

    Sorted by version rather than taken in last_updated order: a patch
    to an older series can be pushed after a newer one, and
    7.14.1-full landing after 10.1.0-full would otherwise read as an
    upgrade. The flavour comes from our own default rather than being
    hardcoded, so publishing a "-base" variant first cannot make us
    chase a tag we cannot use.
    """
    url = ("https://hub.docker.com/v2/repositories/%s/tags"
           "?page_size=100&ordering=last_updated" % image)
    try:
        with DIRECT.open(url, timeout=20) as r:
            results = json.load(r)["results"]
    except Exception as exc:                        # noqa: BLE001
        return None, str(exc)
    want = re.compile(r"^[0-9]+(\.[0-9]+)*-%s$" % re.escape(flavour))
    tags = [t["name"] for t in results
            if isinstance(t.get("name"), str) and want.match(t["name"])]
    if not tags:
        return None, "no %s tags matched" % flavour
    return max(tags, key=vkey), None


def zot_versions(registry, namespace, repo):
    """The distinct upstream versions published under a wheel repo.

    Read through wheelhouse.parse_tag so the tag grammar has one
    definition. Tags that parse to no version are dropped rather than
    shown: triton-wheel still carries pre-ARCH_TAG tags like
    10.1.0-full-gfx950, which have a ROCm version and no Triton one,
    and reporting those as "-" would read as "nothing published".
    """
    url = "http://%s/v2/%s/%s/tags/list" % (registry, namespace, repo)
    with DIRECT.open(url, timeout=15) as r:
        tags = json.load(r).get("tags") or []
    seen = []
    for tag in tags:
        parsed = wheelhouse.parse_tag(tag)
        if not parsed:
            continue
        version = parsed[0]
        if version in ("-", "") or version in seen:
            continue
        seen.append(version)
    return sorted(seen, key=vkey, reverse=True)


# ─── comparison ───────────────────────────────────────────────────

def vkey(s):
    """A sortable key for a version-ish string.

    Leading "v" and any trailing flavour are ignored, so "v2.15.0",
    "2.15.0" and "10.1.0-full" all reduce to the numbers that order
    them. Anything with no digits sorts first, which only happens for
    values that are never compared.
    """
    return tuple(int(p) for p in re.findall(r"[0-9]+", s or ""))


def normalise(value, how):
    """Bring an upstream answer into the space our default lives in."""
    if value is None:
        return None
    if how == "strip_v":
        return value[1:] if value.startswith("v") else value
    if how == "toml_channel":
        m = re.search(r'channel\s*=\s*"([^"]+)"', value)
        return m.group(1) if m else None
    return value


def status_of(var, upstream, default):
    """One of: pinned, ?, current, behind, ahead, differs.

    Never silently "current". String equality is wrong for four of the
    thirteen - PYTORCH_VERSION is "2.14.1" against a "v2.14.1" tag,
    ROCM_VERSION carries a flavour suffix, TRITON_REF is a sha - so
    both sides are normalised first and only then compared.
    """
    # Equality first, even for a deliberately-pinned row. "pinned"
    # explains why a row may legitimately differ; when it does not
    # differ there is nothing to explain, and saying "pinned" there
    # hides the one fact the reader wanted — UCX_REF happens to be on
    # upstream's latest today, and that is worth seeing.
    if upstream is not None and upstream == default:
        return "current"
    if var in PINNED:
        return "pinned"
    if upstream is None:
        return "?"
    up, cur = vkey(upstream), vkey(default)
    if up and cur and up != cur:
        return "behind" if up > cur else "ahead"
    return "differs"


# KNOWN LIMITATION — a pin on a release candidate always reports
# "ahead", and the report cannot say why.
#
# STRICT_SEMVER_REPOS filters candidates out of "upstream latest"
# deliberately, because LMCache and aiter flag theirs as full releases.
# So when we pin one on purpose — LMCACHE_REF sat at v0.5.8rc1 from
# 2026-11-09 to 2026-11-23, because it was the only tag that served at
# VLLM_REF=v0.34.0 — upstream latest comes back v0.5.7.post1, vkey()
# ranks our rc above it, and the row reads "ahead of upstream". It is
# not: it is ahead of the newest *release*, which is the question this
# tool is not asking.
#
# PINNED cannot express it either: that list explains rows that are
# behind, and --bump already leaves "ahead" alone, so nothing is
# proposed wrongly. The cost is a row in the "odd" list that a reader
# has to recognise, and a comment in rocm-bake.hcl to recognise it by.
#
# Fixing it means a third state — "pinned to a prerelease, upstream's
# newest release is X" — which needs the unfiltered tag list as well
# as the filtered one, and a rule for when a prerelease pin is current
# (its own series' release has not shipped) versus stale (it has).
# Worth doing the next time a prerelease pin lasts longer than this
# one did.


# ─── gathering ────────────────────────────────────────────────────

def upstream_of(comp, defaults):
    """(latest, error) for one component, never raising."""
    kind, spec = comp["source"][0], comp["source"][1]
    if kind == "none":
        return None, None
    if kind == "gh":
        raw, err = gh_latest(spec)
        return normalise(raw, comp["norm"]), err
    if kind == "hub":
        # The flavour we actually run, taken from our own default.
        flavour = defaults.get(comp["var"], "").rsplit("-", 1)[-1]
        raw, err = hub_latest(spec, flavour or "full")
        return normalise(raw, comp["norm"]), err
    if kind == "pin":
        repo, path, ref_var, tmpl, shape = spec
        ref = tmpl.format(defaults.get(ref_var, ""))
        text, err = gh_file(repo, path, ref)
        if text is None:
            return None, err
        return normalise(text, "toml_channel" if shape == "toml_channel"
                         else comp["norm"]), None
    return None, "unknown source %r" % kind


def collect(defaults, registry, namespace, use_zot):
    """Every component's row, gathered concurrently.

    Threads because thirteen serial round-trips through a proxy is
    twenty seconds of nothing. Six at a time: the GitHub budget is
    ~5000/hour authenticated and this costs fifteen requests, so the
    cap is about being a good citizen of the shared NAT rather than
    about rate limits.
    """
    zot_error = None
    tags = {}
    if use_zot:
        repos = [c["wheel_repo"] for c in COMPONENTS if c["wheel_repo"]]
        try:
            with ThreadPoolExecutor(max_workers=6) as pool:
                got = pool.map(
                    lambda r: zot_versions(registry, namespace, r), repos)
                tags = dict(zip(repos, got))
        except Exception as exc:                    # noqa: BLE001
            # One message for the column, not one per row: the registry
            # being unreachable is a single fact about the network.
            zot_error = str(exc)
            tags = {}

    with ThreadPoolExecutor(max_workers=6) as pool:
        found = list(pool.map(lambda c: upstream_of(c, defaults), COMPONENTS))

    rows = []
    for comp, (upstream, err) in zip(COMPONENTS, found):
        default = defaults.get(comp["var"], "")
        # A wheel repo whose tag encodes some other variable cannot
        # answer "which versions of this do we have published".
        published = ([] if comp.get("tag_var")
                     else tags.get(comp["wheel_repo"]) or [])
        rows.append(dict(
            comp=comp,
            upstream=upstream,
            error=err,
            published=published,
            default=default,
            status=status_of(comp["var"], upstream, default),
        ))
    return rows, zot_error


# ─── report ───────────────────────────────────────────────────────

# Column widths for the terminal report. The header and the rows read
# the same constants so they cannot drift apart, and every cell is
# clamped to its width -- one over-long cell shifts every column after
# it and the table stops being readable. LMCACHE_REF did exactly that:
# five published tags rendered "v0.5.8rc1, v0.5.8, v0.5.7.post1 +2
# more", 39 characters in a 26-character column, and pushed `pinned`
# and `status` out of line for that row alone.
COL_VAR, COL_UPSTREAM, COL_PUBLISHED, COL_PINNED = 18, 16, 26, 16


def fmt_published(versions, limit=3, width=None):
    """The published versions, never wider than the column.

    Drops entries until the result fits rather than truncating the
    whole string, so what is shown stays a complete version and the
    "+N more" count stays honest about everything omitted. Only if a
    single version cannot fit is it cut, which no real tag here is
    close to.
    """
    if not versions:
        return "-"
    total = len(versions)
    for n in range(min(limit, total), 0, -1):
        extra = total - n
        shown = ", ".join(versions[:n])
        if extra:
            shown = "%s +%d more" % (shown, extra)
        if width is None or len(shown) <= width:
            return shown
    tail = " +%d more" % (total - 1) if total > 1 else ""
    room = max(1, width - len(tail) - 1)
    return versions[0][:room] + "\u2026" + tail


def clamp(value, width):
    """No cell may exceed its column, whatever it is."""
    value = value or "-"
    return value if len(value) <= width else value[:width - 1] + "\u2026"


SHA_RE = re.compile(r"^[0-9a-f]{20,}$")


def short(value):
    """A 40-character sha in a fixed-width column destroys the table.

    Abbreviated the way git does, and only for something that is
    actually a sha — a version string is short already and truncating
    one would be a lie.
    """
    if value and SHA_RE.match(value):
        return value[:12]
    return value or "-"


def print_report(rows, zot_error, use_zot):
    print("\n\033[1mVersions\033[0m  upstream latest, "
          "published wheels, our pins\n")
    header = "  \033[2m%-*s %-*s %-*s %-*s %s\033[0m"
    row = "  \033[36m%-*s\033[0m %-*s %-*s %-*s %s"
    print(header % (COL_VAR, "variable", COL_UPSTREAM, "upstream",
                    COL_PUBLISHED, "published", COL_PINNED, "pinned",
                    "status"))
    for r in rows:
        pub = ("n/a" if (use_zot and zot_error)
               else fmt_published(r["published"], width=COL_PUBLISHED))
        if not use_zot:
            pub = "-"
        # status is last, so it is the one cell that cannot push
        # anything out of line and is left whole.
        print(row % (COL_VAR, clamp(r["comp"]["var"], COL_VAR),
                     COL_UPSTREAM, clamp(short(r["upstream"]), COL_UPSTREAM),
                     COL_PUBLISHED, clamp(pub, COL_PUBLISHED),
                     COL_PINNED, clamp(short(r["default"]), COL_PINNED),
                     status_label(r["comp"]["var"], r["status"])))

    print("\n  \033[2mupstream for TRITON_* is what pytorch/pytorch pins "
          "at its release tag;\n  for RUST_VERSION, what vllm-project/vllm "
          "pins at its.\033[0m")
    for r in rows:
        tag_var = r["comp"].get("tag_var")
        if tag_var and use_zot:
            print("  \033[2mpublished is blank for %s: %s tags carry "
                  "%s, not %s.\033[0m"
                  % (r["comp"]["var"], r["comp"]["wheel_repo"], tag_var,
                     r["comp"]["var"]))
    if use_zot and zot_error:
        print("  \033[2mpublished: registry unreachable (%s)\033[0m"
              % zot_error.splitlines()[0][:60])
    summarise(rows)


def status_label(var, status):
    if status == "pinned":
        return "pinned (%s)" % PINNED[var]
    return status


def summarise(rows):
    behind = [r for r in rows if r["status"] == "behind"]
    unknown = [r for r in rows if r["status"] == "?"]
    odd = [r for r in rows if r["status"] in ("ahead", "differs")]
    if behind:
        print("\n  %d behind: %s" % (
            len(behind), ", ".join(r["comp"]["var"] for r in behind)))
        print("  Bump it in rocm-bake.hcl, then: make version-scrub")
    if odd:
        print("  %d not comparable: %s" % (
            len(odd), ", ".join("%s (%s)" % (r["comp"]["var"], r["status"])
                                for r in odd)))
    # A persistent "?" is the failure mode nobody notices, because it
    # is not "behind" and so files no issue. Name the rows and the
    # reason every time rather than letting them blend into the table.
    if unknown:
        print("  %d lookup(s) failed: %s" % (
            len(unknown), ", ".join(r["comp"]["var"] for r in unknown)))
        for r in unknown:
            err = r["error"]
            if isinstance(err, list):
                err = err[0] if err else "?"
            print("      %-18s %s" % (r["comp"]["var"], str(err)[:90]),
                  file=sys.stderr)
    if not behind and not unknown and not odd:
        print("\n  all %d pins current." % len(rows))


def markdown_report(rows, zot_error, use_zot):
    """The same rows as GFM, for the weekly issue body."""
    out = ["| Variable | Upstream | Published | Pinned | Status |",
           "| --- | --- | --- | --- | --- |"]
    for r in rows:
        if not use_zot:
            pub = "n/a"
        elif zot_error:
            pub = "n/a"
        else:
            pub = fmt_published(r["published"])
        out.append("| `%s` | %s | %s | `%s` | %s |" % (
            r["comp"]["var"], r["upstream"] or "-", pub,
            r["default"] or "-", status_label(r["comp"]["var"], r["status"])))
    unknown = [r["comp"]["var"] for r in rows if r["status"] == "?"]
    if unknown:
        out += ["", "Lookups that failed: %s." % ", ".join("`%s`" % u
                                                           for u in unknown)]
    out += ["",
            "`TRITON_VERSION` and `TRITON_REF` track what pytorch/pytorch "
            "pins at its release tag; `RUST_VERSION` tracks what "
            "vllm-project/vllm pins at its."]
    return "\n".join(out)


# ─── scrub ────────────────────────────────────────────────────────

def readme_table(defaults):
    """The README's version table. Our own pins only - never upstream.

    A live "latest upstream" column could not be checked: it goes stale
    the moment someone else ships, so the gate would fail on unrelated
    pull requests and would be turned off within a month. Restricted to
    rocm-bake.hcl, the table is a pure function of a file in the same
    commit, which is exactly what makes it gateable the way
    check-defaults.py gates the Makefile.

    Published wheel tags are absent for a related reason: the registry
    is a tailnet name, so every reader on GitHub would be looking at
    claims about a host they cannot resolve.
    """
    rows = ["| Component | Upstream | Bake variable | Pinned |",
            "| --- | --- | --- | --- |"]
    for c in COMPONENTS:
        if not c["readme"]:
            continue
        where = ("[%s](%s)" % (c["label"], c["url"]) if c["url"]
                 else "&mdash;")
        rows.append("| %s | %s | `%s` | `%s` |"
                    % (c["name"], where, c["var"],
                       defaults.get(c["var"], "?")))
    return "\n".join(rows)


def bake_table(defaults):
    """The versions table on docs/reference/bake-variables.md."""
    rows = ["| Variable | Default |", "| --- | --- |"]
    for var in BAKE_TABLE_VARS:
        note = BAKE_NOTES.get(var)
        value = note if note else "`%s`" % defaults.get(var, "?")
        rows.append("| `%s` | %s |" % (var, value))
    return "\n".join(rows)


def targets_table(defaults):
    """Target, repository and tag shape on docs/reference/build-targets.md.

    ${ARCH_TAG} is shown as ${ARCH}, the name the rest of the docs use
    for it. The note is derived, not kept: a tag naming neither the
    architecture nor ROCm is one artifact for every card.
    """
    rows = ["| Target | Repository | Versioned tag |", "| --- | --- | --- |"]
    for target, repo, tag in bake_tags(defaults):
        shared = "${ARCH_TAG}" not in tag and "${ROCM_VERSION}" not in tag
        rows.append("| `%s` | `%s` | `%s`%s |"
                    % (target, repo, tag.replace("${ARCH_TAG}", "${ARCH}"),
                       " (no arch, no ROCm)" if shared else ""))
    return "\n".join(rows)


def tags_block(defaults):
    """Those tags with every default filled in.

    This is the block that used to be written by hand and went stale on
    every bump: on 2026-12-17 it still named vLLM v0.34.0, NIXL v1.5.2,
    ATOM v0.1.10 and LMCache v0.5.8 against pins of v0.35.0, v1.6.0,
    v0.1.12 and v0.5.9, and had never listed pytorch-test at all.
    """
    text = (ROOT / "rocm-bake.hcl").read_text()
    if ARCH_TAG_LINE not in text:
        raise ValueError("rocm-bake.hcl no longer derives ARCH_TAG as\n"
                         "    %s\nand tags_block() fills it in that way"
                         % ARCH_TAG_LINE)
    values = dict(defaults)
    values["ARCH_TAG"] = defaults.get("PYTORCH_ROCM_ARCH", "").replace(
        ";", "_")
    lines = ["%s:%s" % (repo, fill("target %s" % target, tag, values))
             for target, repo, tag in bake_tags(defaults)]
    return "```text\n%s\n```" % "\n".join(lines)


def groups_table(defaults):
    """The bake groups and their members."""
    rows = ["| Group | Members |", "| --- | --- |"]
    for group, members in bake_groups():
        rows.append("| `%s` | %s |"
                    % (group, ", ".join("`%s`" % t for t in members)))
    return "\n".join(rows)


def dockerfiles_table(defaults):
    """Which Dockerfile each target is built from.

    The page says once that they all live in docker/, so the directory
    is left off a path that starts with it.
    """
    rows = ["| File | Produces |", "| --- | --- |"]
    for path, targets in bake_dockerfiles(defaults):
        rows.append("| `%s` | %s |"
                    % (path.removeprefix("docker/"),
                       ", ".join("`%s`" % t for t in targets)))
    return "\n".join(rows)


# The images on the Image Lifecycle diagram, in the order they are
# drawn, each with the lines under its name. Which targets these are
# and what to say about them is the only part kept here: the names
# they publish under, the versions and the arrows are all read from
# rocm-bake.hcl.
LIFECYCLE = [
    ("rocm-runtime", ["pruned to one arch", "one layer"]),
    ("pytorch-base", ["+ Python ${PYTHON_VERSION}", "+ dev tools",
                      "+ sccache client"]),
    ("pytorch", ["built from source", "+ HIP/ROCm", "+ our triton wheel"]),
    ("pytorch-run", ["torch wheel installed", "no build tools"]),
]


def lifecycle_diagram(defaults):
    """The Image Lifecycle flowchart: build order among LIFECYCLE.

    An arrow is a named context, a -> b where b takes "target:a", with
    the arrows another path already implies left out. That is build
    order, not layering, and the two differ in one place worth
    knowing: `runtime` is built FROM rocm-runtime and only copies
    site-packages out of `pytorch`, so its arrow from rocm-runtime is
    one of those left out.
    """
    lineage, edges = bake_lineage(), bake_edges()
    repos = {t: repo for t, repo, _tag in bake_tags(defaults)}
    nodes = [t for t, _lines in LIFECYCLE]
    unknown = [t for t in nodes if t not in repos]
    if unknown:
        raise ValueError("LIFECYCLE names %s, which rocm-bake.hcl does not "
                         "build" % ", ".join(unknown))
    ident = {t: re.sub(r"\W", "_", repos[t]) for t in nodes}

    # What each node is built after, among the nodes themselves.
    after = {t: [a for a in nodes if a in edges[t]] for t in nodes}

    def reaches(a, t, seen=()):
        return any(b == a or (b not in seen and reaches(a, b, seen + (t,)))
                   for b in after[t])

    out = ["```mermaid", "flowchart LR"]
    arrows = []
    for t in nodes:
        sdk = SDK_IMAGE_RE.search("\n".join(lineage[t]))
        if sdk:
            out.append('    upstream["%s"]'
                       % fill("SDK_IMAGE", sdk.group(1), defaults))
            arrows.append("    upstream --> %s" % ident[t])
    if not arrows:
        raise ValueError("none of %s sets SDK_IMAGE in the shape "
                         "lifecycle_diagram() reads, so the diagram has "
                         "no upstream image" % ", ".join(nodes))
    for t, lines in LIFECYCLE:
        text = "<br/>".join(["<b>%s</b>" % repos[t]]
                            + [fill("LIFECYCLE %s" % t, line, defaults)
                               for line in lines])
        out.append('    %s["%s"]' % (ident[t], text))
        arrows += ["    %s --> %s" % (ident[a], ident[t])
                   for a in after[t]
                   if not any(b != a and reaches(a, b) for b in after[t])]
    return "\n".join(out + arrows + ["```"])


GENERATORS = {"VERSIONS": readme_table, "BAKE_VERSIONS": bake_table,
              "BUILD_TARGETS": targets_table, "BUILD_TAGS": tags_block,
              "BUILD_GROUPS": groups_table,
              "BUILD_DOCKERFILES": dockerfiles_table,
              "BUILD_LIFECYCLE": lifecycle_diagram}


def splice(text, marker, body):
    """Replace what sits between <!-- BEGIN X --> and <!-- END X -->.

    Markers rather than owning the whole file: these are hand-written
    prose documents with one generated region each, and a generator
    that owned the file would make every future prose edit a generator
    edit.

    The blank lines around the body are load-bearing. Python-Markdown
    only treats raw HTML as a block when it starts one, so a table
    opening on the line directly below the comment risks the tables
    extension never seeing a table. GitHub's sanitiser drops comment
    nodes outright, so both renderers show the table and neither shows
    the marker.
    """
    pat = re.compile(
        r"(<!-- BEGIN %s -->\n)(.*?)(<!-- END %s -->)" % (marker, marker),
        re.S)
    m = pat.search(text)
    if not m:
        return None, None
    # The END marker is inside the match, so the replacement has to put
    # it back. Dropping it left the file with one unterminated block
    # and the second scrub then had nothing to anchor on.
    rebuilt = "%s\n%s\n\n%s" % (m.group(1), body, m.group(3))
    return pat.sub(lambda _: rebuilt, text), m.group(2).strip()


def scrub(defaults, write):
    """Regenerate every marker block. Returns the number that drifted."""
    drifted = 0
    for relpath, marker in SCRUB_TARGETS:
        path = ROOT / relpath
        text = path.read_text()
        try:
            body = GENERATORS[marker](defaults)
        except ValueError as e:
            print("%s: cannot generate %s: %s" % (relpath, marker, e),
                  file=sys.stderr)
            return -1
        updated, current = splice(text, marker, body)
        if updated is None:
            print("%s: no <!-- BEGIN %s --> marker" % (relpath, marker),
                  file=sys.stderr)
            return -1
        if current == body:
            continue
        drifted += 1
        if write:
            path.write_text(updated)
            print("  regenerated %s (%s)" % (relpath, marker))
        else:
            report_drift(relpath, marker, current, body)
    return drifted


def report_drift(relpath, marker, current, wanted):
    """Name the variables that moved, not just "files differ".

    The contributor who bumped VLLM_REF and got a red X needs to see
    that the failure is about their own change and is one command away.
    """
    print("%s: the generated %s table is out of date.\n" % (relpath, marker),
          file=sys.stderr)
    cell = re.compile(r"^\| `?([A-Za-z0-9_ ]+)`? \|.*`([^`]*)` \|$")
    was = {}
    for line in current.splitlines():
        m = cell.match(line.strip())
        if m:
            was[m.group(1).strip()] = m.group(2)
    named = False
    for line in wanted.splitlines():
        m = cell.match(line.strip())
        if not m:
            continue
        key, now = m.group(1).strip(), m.group(2)
        if was.get(key, now) != now:
            named = True
            print("  %-18s table says %s, rocm-bake.hcl says %s"
                  % (key, was[key], now), file=sys.stderr)
    # A block that is not a table of `value` cells - the resolved tags,
    # a row added or removed - names nothing above. Show the lines.
    if not named:
        for line in difflib.unified_diff(
                current.splitlines(), wanted.splitlines(), lineterm="", n=0):
            if line[:1] in "+-" and line[:3] not in ("+++", "---"):
                print("  %s" % line, file=sys.stderr)
    print("\nrocm-bake.hcl is the single source for every version a build\n"
          "reads. These tables are generated from it.\n\n"
          "Run:  make version-scrub\nand commit the result.\n",
          file=sys.stderr)


# ─── bump ─────────────────────────────────────────────────────────

def derived(comp):
    """True for a pin that another of our pins decides.

    TRITON_VERSION, TRITON_REF and RUST_VERSION are read out of the
    pytorch and vllm trees at the refs we pin. There is no "behind"
    for these, only "matches what that tree says" or not, and a
    mismatch in either direction builds a stack whose parts disagree.
    """
    return comp["source"][0] == "pin"


def bump_plan(rows):
    """(moves, held): what --bump would write, and what it leaves.

    A move is a row that is behind its upstream, or a derived pin that
    differs from what its parent says. "ahead" and "differs" are never
    moved: LMCACHE_REF sits on an rc past upstream's latest release on
    purpose, and a comparison this file cannot order is not one to act
    on unattended.
    """
    moves, held = [], []
    for r in rows:
        var, new, old = r["comp"]["var"], r["upstream"], r["default"]
        if new is None or new == old:
            continue
        # A held pin is usually also in PINNED, whose status hides
        # which way it differs, so the order is checked here.
        newer = (r["status"] == "behind"
                 or (var in BUMP_HOLD and vkey(new) > vkey(old)))
        if not (newer or derived(r["comp"])):
            continue
        if var in BUMP_HOLD:
            held.append((var, old, new, BUMP_HOLD[var]))
        elif var in SHELL_PINS:
            held.append((var, old, new, "not a rocm-bake.hcl variable"))
        else:
            moves.append((var, old, new))
    return moves, held


def set_default(text, var, value):
    """rocm-bake.hcl with one variable's default replaced, or None."""
    for pattern in (VAR_ONELINE_RE, VAR_RE):
        for m in pattern.finditer(text):
            if m.group("name") != var:
                continue
            d = DEF_RE.search(m.group("body"))
            if not d:
                return None
            at = m.start("body") + d.start("value")
            return text[:at] + value + text[at + len(d.group("value")):]
    return None


def bump():
    """Move every movable pin, then scrub. Prints the PR body.

    In passes, because the pins are not independent: TRITON_* is read
    from pytorch at PYTORCH_VERSION and RUST_VERSION from vllm at
    VLLM_REF, so what they should be is only knowable after their
    parent has moved. Three passes is one more than the deepest chain
    here needs; the bound is so a lookup that flaps cannot loop.
    """
    path = ROOT / "rocm-bake.hcl"
    moved, held, unknown = {}, [], []
    for _ in range(3):
        defaults = bake_defaults()
        defaults.update(shell_pins())
        rows, _err = collect(defaults, "", "", use_zot=False)
        moves, held = bump_plan(rows)
        unknown = [r["comp"]["var"] for r in rows if r["status"] == "?"]
        if not moves:
            break
        text = path.read_text()
        for var, old, new in moves:
            updated = set_default(text, var, new)
            if updated is None:
                held.append((var, old, new, "no default found to rewrite"))
                continue
            text = updated
            # First old value, last new one, across passes.
            moved[var] = (moved.get(var, (old,))[0], new)
        path.write_text(text)

    if moved:
        defaults = bake_defaults()
        defaults.update(shell_pins())
        # stdout is the pull request body; scrub narrates on it.
        with contextlib.redirect_stdout(sys.stderr):
            scrub(defaults, write=True)

    out = []
    if moved:
        out += ["| Variable | Was | Now |", "| --- | --- | --- |"]
        out += ["| `%s` | `%s` | `%s` |" % (v, a, b)
                for v, (a, b) in moved.items()]
    else:
        out.append("Nothing to move.")
    if held:
        out += ["", "Behind upstream and **not** moved here:", ""]
        out += ["- `%s` `%s` → `%s`: %s." % h for h in held]
    if unknown:
        out += ["", "Lookups that failed, so these were not compared: %s."
                % ", ".join("`%s`" % u for u in unknown)]
    print("\n".join(out))
    return 0


# ─── entry ────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--markdown", action="store_true",
                    help="emit the report as a markdown table")
    ap.add_argument("--no-zot", action="store_true",
                    help="skip the published-wheels column")
    ap.add_argument("--registry", default=None,
                    help="registry host (default: bake's REGISTRY)")
    ap.add_argument("--namespace", default=None,
                    help="registry namespace (default: REGISTRY_NAME)")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--scrub", action="store_true",
                      help="rewrite the generated tables in place")
    mode.add_argument("--scrub-check", action="store_true",
                      help="report drift in those tables, write nothing")
    mode.add_argument("--bump", action="store_true",
                      help="move every pin that is behind upstream, in "
                           "rocm-bake.hcl, then scrub")
    args = ap.parse_args()

    defaults = bake_defaults()
    # Pins that live in shell rather than the bake file; see
    # SHELL_PINS. Merged here so every consumer below -- the
    # report, the status column, upstream_of -- treats them
    # exactly like a bake default.
    defaults.update(shell_pins())

    if args.scrub or args.scrub_check:
        if args.markdown or args.no_zot or args.registry or args.namespace:
            print("--scrub reads rocm-bake.hcl only; it takes no network "
                  "options", file=sys.stderr)
            return 2
        drifted = scrub(defaults, write=args.scrub)
        if drifted < 0:
            return 2
        if args.scrub:
            if not drifted:
                print("  version tables already current")
            return 0
        return 1 if drifted else 0

    # gh is the only way onto api.github.com from here, so say so once
    # rather than printing thirteen "?" rows and leaving the reason to
    # be guessed.
    if shutil.which("gh") is None:
        print("gh not found: version-check needs the GitHub CLI.",
              file=sys.stderr)
        return 0

    if args.bump:
        return bump()

    registry = args.registry or os.environ.get("REGISTRY") \
        or defaults.get("REGISTRY", "")
    namespace = args.namespace or os.environ.get("REGISTRY_NAME") \
        or defaults.get("REGISTRY_NAME", "")
    use_zot = not args.no_zot and bool(registry and namespace)

    rows, zot_error = collect(defaults, registry, namespace, use_zot)

    if args.markdown:
        print(markdown_report(rows, zot_error, use_zot))
    else:
        print_report(rows, zot_error, use_zot)
    return 0


if __name__ == "__main__":
    sys.exit(main() or 0)
