#!/bin/bash
# vm-test.sh - serve a model through the published wheels, in a guest.
#
# Runs IN THE GUEST, not on the runner. .github/workflows/vm.yml boots
# a QEMU guest whose GPU is rocjitsu emulating a gfx1250
# (serving/vm-fleet.xml), copies this file and serving/vm-platform
# into it, and runs it there. Nothing is built: the wheels come from
# the public index with pip, which is the point. This is the only
# place the gfx1250 wheels are executed at all, because no machine we
# have carries that card.
#
# Five stages, named as .builders/vmsite.py names them. Three run
# unless told otherwise:
#
#   install      the driver loaded on the emulated card, the runtime
#                package, the wheels, and torch computing on the card
#   vllm         vLLM alone: /health, then one completion
#   lmcache      vLLM with LMCache's MP server behind it: one prefix
#                prefilled twice, and LMCache's own log saying it
#                stored the blocks and gave them back
#
# and two run when STAGES names them, the L2 tiers:
#
#   nixl-nvme    the same, with LMCache's NIXL adapter writing to the
#                guest's NVMe: stored, both processes restarted, and
#                the prefix served back off the drive
#   nixl-nvmeof  the same again on a namespace reached over RDMA
#
# All five pass in a guest on snoc-strix, in about twelve minutes
# (2026-12-17). The last two are not in the default because each
# starts two engines and nobody has timed that on a hosted runner,
# where one start has taken six minutes; the default moves when a
# dispatch that names them has passed there.
#
# A summary is written whatever happens, to ${OUT}/summary.json, and
# the exit status is 1 if any stage failed. A check that fails stops
# its own stage, not the script: the stage after a failed one is
# recorded as not run, so the page shows where it stopped.
#
# Usage, in the guest:  ./vm-test.sh
#
# Env:
#   ARCH             gfx1250. The emulator models no other generation.
#   INDEX_URL        the pip index the wheels are installed from
#   MODEL            a model small enough to interpret: every kernel
#                    it runs is emulated
#   STAGES           which of the stages to run
#                    (default: install vllm lmcache)
#   STARTUP_TIMEOUT  seconds vLLM may take to answer /health
#   GPU_UTIL         vLLM's --gpu-memory-utilization (default 0.8)
#   VRAM_MB          VRAM the driver is loaded with, when this script
#                    loads it (default 4096); see gpu_up
#   EXTENSIBLE_KV    auto, on or off: vLLM's extensible KV cache
#   USE_VMM_API      auto, true or false: KV transfer by fd or by handle
#   ATTN_BACKEND     the attention backend named to vLLM, or auto
#   VLLM_EXTRA_ARGS  further flags for `vllm serve`, space separated
#   OUT              where logs and summary.json go (default: ./out)
#   RUN_URL, RUN_SHA, QEMU_TOOL   recorded in the summary, not used

set -uo pipefail

ARCH="${ARCH:-gfx1250}"
ROCM_SERIES="${ROCM_SERIES:-10.2}"
INDEX_URL="${INDEX_URL:-https://sbates130272.github.io/rocm-bake/data/wheels/rocm${ROCM_SERIES}/${ARCH}/}"
MODEL="${MODEL:-nickypro/tinyllama-15M}"
CTX="${CTX:-256}"
STAGES="${STAGES:-install vllm lmcache}"

# LMCache stores whole chunks and never a partial one, so the shared
# prefix below has to span several. The serving stack uses 256 tokens;
# 64 here, because every token of that prefix is prefilled twice on a
# GPU that interprets its own instructions, and three 64-token chunks
# prove the same thing as three 256-token ones.
CHUNK_SIZE="${CHUNK_SIZE:-64}"
L1_SIZE_GB="${L1_SIZE_GB:-1}"
LMCACHE_PORT="${LMCACHE_PORT:-5555}"
LMCACHE_API_PORT="${LMCACHE_API_PORT:-8080}"
# The attention backend every engine is started with; see the comment
# in serve_once. "auto" restores vLLM's own choice, which on ROCm is
# AITER's and cannot prefill on a head-size-48 model.
ATTN_BACKEND="${ATTN_BACKEND:-TRITON_ATTN}"
# vLLM's extensible KV cache, and with it the way a connector hands
# the KV cache over. Both follow the card unless told otherwise: on
# EXTENSIBLE_KV_MIN_GB or more the cache is left on and the connector
# exports by file descriptor, which is what the serving stack does;
# below that the cache is turned off and the connector falls back to
# a HIP IPC handle. serve_once and cached_engine_up say why.
EXTENSIBLE_KV="${EXTENSIBLE_KV:-auto}"
EXTENSIBLE_KV_MIN_GB="${EXTENSIBLE_KV_MIN_GB:-4}"
USE_VMM_API="${USE_VMM_API:-auto}"
# Words, not tokens, and deliberately more than CHUNK_SIZE tokens'
# worth: a prefix shorter than one chunk is never stored, and the
# stage would then fail against a working cache.
PREFIX_WORDS="${PREFIX_WORDS:-200}"
GPU_UTIL="${GPU_UTIL:-0.8}"
# Megabytes of VRAM the driver is loaded with, when this script is the
# one that loads it; see gpu_up. 4096 is the least that leaves the
# extensible KV cache anything, and what it costs is the emulator's
# memory on the host: 1.3 GiB at this size, 5.3 GiB at 8192, beside a
# guest of 8 GiB on a runner that has 16.
VRAM_MB="${VRAM_MB:-4096}"
# Per ATTEMPT, not for the stage. An engine that is going to come up
# does so in 85-120s in a guest on snoc-strix with the extensible KV
# cache on, a third longer than without it, because sizing that cache
# is a warmup of real prefills. A hosted runner needed 300-450s
# without it, so it will want about 600 with; one that is stuck does
# not recover. 900 is above every start there is reason to expect.
STARTUP_TIMEOUT="${STARTUP_TIMEOUT:-900}"
# A second engine when the first is stuck, because a stuck one has a
# signature and a fresh process does not inherit it: the guest spins
# a core, the emulator is idle, and the translator's diagnostic count
# stops at 781 where a good start walks it to 7077.
#
# The cause is the queue eviction described at
# HSA_USERPTR_FOR_PAGED_MEM below, and with that set no start has
# stuck: twelve in twelve reached /health on 2026-12-16, three of
# them with compaction forced throughout. The retry stays as the
# bound on whatever else can evict a queue -- the kernel evicts for a
# full card too -- so that it costs one attempt and not the job. An
# engine that EXITS is not retried.
SERVE_ATTEMPTS="${SERVE_ATTEMPTS:-2}"
# One request. In a guest on snoc-strix a 16-token completion takes
# 29s and a 200-word prefill 6s; a hosted runner has taken 620-893s
# for the completion, which is why this is not 900.
REQUEST_TIMEOUT="${REQUEST_TIMEOUT:-1200}"
PORT="${PORT:-8000}"
VENV="${VENV:-${HOME}/venv}"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUT="${OUT:-${HERE}/out}"

ALL_STAGES="install vllm lmcache nixl-nvme nixl-nvmeof"

# The runtime's libraries are not on the loader's path in the guest
# image, and torch's own are linked against them: without this the
# import dies on libroctx64.so.4.
export LD_LIBRARY_PATH="/opt/rocm/lib${LD_LIBRARY_PATH:+:${LD_LIBRARY_PATH}}"
# hipBLASLt's gfx1250 kernels give wrong results on the A0 stepping the
# emulator presents, and the library it wants for that stepping
# (gfx1250v0) is not in the runtime package. With this set, a GEMM on
# the card matches the CPU's.
export TORCH_BLAS_PREFER_HIPBLASLT=0
# The emulator loses a queue that the guest kernel takes away and
# gives back while a process is waiting on it, and this keeps the
# kernel from having a reason to.
#
# By default the runtime takes its system memory as ordinary user
# pages and registers them with the GPU as a userptr. Those pages are
# movable, so when the guest compacts memory it migrates them, the MMU
# notifier invalidates the registration, and KFD evicts every queue
# the process has and restores them a few milliseconds later:
#
#   compact_zone -> migrate_pages -> try_to_migrate_one
#     -> amdgpu_amdkfd_evict_userptr -> kfd_process_evict_queues
#     -> mes_v12_1_remove_hw_queue, once for each queue
#   amdgpu_amdkfd_restore_userptr_worker -> kfd_process_restore_queues
#     -> mes_v12_1_add_hw_queue, once for each queue
#
# rocjitsu c1beef0 answers both. But a queue that is added back with
# packets already in it is not looked at until its doorbell is written
# again, and a process that is waiting for those packets has no reason
# to write it. So it waits for ever, with the emulator idle. Read out
# of a hung engine on 2026-12-16:
#
#   compute queue   write 353   read 271    82 dispatches never taken
#   utility queue   write  37   read  36    one PM4 never taken
#   evicted_ms      67                      one eviction, restored
#
#   hipModuleLoadDataEx -> hsa_executable_freeze -> RegionMemory::Freeze
#     -> GpuAgent::InvalidateCodeCaches -> AqlQueue::ExecutePM4
#     -> hsa_signal_wait_scacquire -> InterruptSignal::WaitRelaxed
#
# That is the hang this lane was parked on, and it is not vLLM's.
# Measured in a torch loop on 2026-12-17, with compaction forced: a
# loop that waits after each operation stops at the first eviction, 2
# packets pending; the same loop that never waits is evicted ten times
# and carries on, because its next submission rings the doorbell; and
# a loop that polls instead of waiting, and rings the doorbell once
# when it has stalled for 5 s, completes 0.03 s later, twice in two.
#
# It looked random because it needs the guest to compact at the wrong
# moment. The one start that hung unprovoked on the 16th was the first
# after the install; the eleven after it did not, with no eviction in
# any of them.
#
# With this set the runtime takes that memory from KFD instead, and
# compaction no longer reaches it: with compaction forced sixteen
# times through each start, three starts in three reached /health with
# no eviction, where the one without this hung after nineteen.
#
# A workaround for an emulator bug and not a setting to copy: on a
# card the default is the right one. HSA_USERPTR_FOR_PAGED_MEM=1 in
# the environment puts it back, for anyone re-checking a new rocjitsu.
export HSA_USERPTR_FOR_PAGED_MEM="${HSA_USERPTR_FOR_PAGED_MEM:-0}"

mkdir -p "${OUT}/stages"

say() { printf '\n== %s\n' "$*"; }
now() { date +%s.%N; }
since() { awk -v a="$1" -v b="$(now)" 'BEGIN { printf "%.1f", b - a }'; }
# One line, no tabs: these go into a tab-separated file.
flat() { printf '%s' "$*" | tr '\t\n' '  ' | cut -c1-300; }

STAGE=""
begin() {
    STAGE="$1"
    mkdir -p "${OUT}/stages/${STAGE}"
    : > "${OUT}/stages/${STAGE}/checks.tsv"
    : > "${OUT}/stages/${STAGE}/metrics.tsv"
    say "stage ${STAGE}"
}
# check <pass|fail|skip> <name> [detail]
check() {
    printf '%s\t%s\t%s\n' "$1" "$(flat "$2")" "$(flat "${3:-}")" \
        >> "${OUT}/stages/${STAGE}/checks.tsv"
    printf '  %-4s %s%s\n' "$1" "$2" "${3:+: $3}"
}
metric() { printf '%s\t%s\n' "$1" "$2" >> "${OUT}/stages/${STAGE}/metrics.tsv"; }
failed() { grep -q '^fail' "${OUT}/stages/$1/checks.tsv" 2>/dev/null; }
wanted() { case " ${STAGES} " in *" $1 "*) return 0 ;; esac; return 1; }
skip_stage() { begin "$1"; check skip "$2" "${3:-}"; }
# The log it is redirected into belongs to this user, not to root.
apt() { sudo DEBIAN_FRONTEND=noninteractive apt-get "$@"; }
as_root() { sudo -n "$@"; }

# Put the NIXL runtime where lmcache_nixl can find it.
#
# WORKAROUND, and the bug is ours. The published lmcache wheel's
# lmcache_nixl extension is linked with an absolute RPATH from the
# container that built it:
#
#   RPATH:  /opt/venv/lib/python3.14/site-packages/.nixl_rocm.mesonpy.libs
#   NEEDED: libnixl.so
#
# The image's venv is at /opt/venv, so it resolves there and every
# image-based test passes. Installed into a venv anywhere else, which
# is how a user installs it, the import fails with "libnixl.so: cannot
# open shared object file". The library is present, under the nixl
# package's own directory; only the path is wrong. Measured against
# lmcache 0.5.8+rocm10.2.0 on 2026-11-24, and the same of 0.5.9 on
# 2026-12-16.
#
# The fix belongs in docker/Dockerfile.lmcache, making that RPATH
# $ORIGIN-relative. Until then this is what lets the nixl-* stages
# load the adapter at all. Harmless when the directory is absent.
add_nixl_libs() {
    local d
    for d in "${VENV}"/lib/python*/site-packages/.nixl_rocm.mesonpy.libs; do
        [ -d "${d}" ] || continue
        case ":${LD_LIBRARY_PATH}:" in
            *":${d}:"*) ;;
            *) export LD_LIBRARY_PATH="${d}:${LD_LIBRARY_PATH}" ;;
        esac
    done
}

# Take the translator's diagnostics out of a server log.
#
# Every code object the runtime loads goes through the guest's gfx1250
# B0-to-A0 translator, which prints one line per block it had to
# legalize. The first run on a hosted runner wrote 7,077 of them into a
# 7,436-line vllm.log, and the one line that said why the engine had
# stopped was in the other 359.
#
# Not thrown away: they are counted here, and a digest of the distinct
# ones is kept beside the log, because a count that moves between two
# builds is a statement about the kernels in our wheels.
# The exceptions a server log names, each once, in the order raised.
#
# In that order because the last one is vLLM's wrapper -- "Engine core
# initialization failed. See root cause above" -- and the first is the
# root cause it means. Two probes are left out, because every start
# makes them, fails, warns and carries on, and their tracebacks would
# otherwise be the "first error" of a start that failed for another
# reason: vLLM's for a CUDA nixl_ep, and torchvision's for torchcodec.
errors_in() {
    grep -aE '(Error|Exception): ' "$1" 2> /dev/null \
        | grep -avE "import_utils.py|No module named '(torchcodec|nixl_ep[a-z0-9_]*)'|No usable nixl_ep" \
        | sed -E 's/^\([A-Za-z]+ pid=[0-9]+\) [A-Z]+ [0-9-]+ [0-9:]+ \[[^]]+\] //' \
        | awk '!seen[$0]++' | cut -c1-400
}

TRANSLATOR_RE='^\[hsa-hotswap-rj\] warning: translation diagnostic'
quiet_log() {
    local log="$1" digest="${1%.log}.translator.txt" n
    [ -s "${log}" ] || return 0
    n=$(grep -acE "${TRANSLATOR_RE}" "${log}" || true)
    metric translator_warnings "${n:-0}"
    [ "${n:-0}" -gt 0 ] || return 0
    grep -aE "${TRANSLATOR_RE}" "${log}" \
        | sed -E 's/ source_id=[^ ]+//; s/ guest_offset=[^ ]+//' \
        | sort | uniq -c | sort -rn > "${digest}"
    grep -avE "${TRANSLATOR_RE}" "${log}" > "${log}.tmp"
    mv "${log}.tmp" "${log}"
    echo "  ${n} translator diagnostics moved to $(basename "${digest}")"
}

# Bytes of VRAM the driver was loaded with; 0 when it cannot be read.
vram_bytes() {
    cat /sys/class/drm/card*/device/mem_info_vram_total 2> /dev/null \
        | sort -n | tail -n 1 | grep . || echo 0
}

# Whether vLLM's extensible KV cache is left on.
extensible_kv() {
    case "${EXTENSIBLE_KV}" in
        on) return 0 ;;
        off) return 1 ;;
    esac
    [ "$(vram_bytes)" -ge $((EXTENSIBLE_KV_MIN_GB << 30)) ]
}

# ─── the card ────────────────────────────────────────────────────
#
# amdgpu is blacklisted in the guest image and loaded by its
# /usr/local/bin/amdgpu-probe, with the parameters an emulated card
# needs. One of them decides how much memory the card has, and it is
# not the emulator: rocjitsu gives the device 432 GiB behind a 256 GiB
# BAR, and the probe passes vramlimit=1024.
#
# 1 GiB is enough to serve and not enough for the path the serving
# stack takes. vLLM's extensible KV cache keeps a margin free whose
# floor on ROCm is 3 GiB, so on 1 GiB it has to be turned off, and
# without it a KV connector cannot export by file descriptor. So the
# lane loads the driver itself, with VRAM_MB in place of 1024, when
# whoever booted the guest has left that to it: qemu-tool-action with
# `gpu: false`, and a firmware set beside this script. A guest whose
# driver is already loaded is used as it is, at whatever size that is.
#
# It has to be the first load. The parameter can be written while the
# driver is loaded, but a device that is unbound and bound again does
# not come back on rocjitsu c1beef0: the second init stops in MES
# bring-up and the emulator logs "the driver is likely spinning on a
# status bit this device never sets" (2026-12-17). Unloading the
# module is no better; the image says it has been seen to GPF.
#
# The probe run is a copy of the image's with that one line changed,
# so every other parameter stays the image's own. After it,
# `amdgpu-probe --status` says "stranded", which only means the live
# parameters are not the ones that file lists.
PROBE=/usr/local/bin/amdgpu-probe
GPU_NOTE=""

# gpu_up -> 0 with the driver bound; GPU_NOTE says how, or why not.
gpu_up() {
    local st fw="${HERE}/gpu-firmware.tar" tmp f n mine
    st=$("${PROBE}" --status 2> /dev/null | tail -n 1)
    case "${st}" in
        loaded|stranded)
            GPU_NOTE="loaded before this script ran"
            [ "$(vram_bytes)" -gt 0 ] && return 0
            GPU_NOTE="amdgpu is loaded and reports no VRAM"
            return 1 ;;
        nofirmware|ready) ;;
        *)
            GPU_NOTE="amdgpu-probe --status says '${st:-nothing}'"
            return 1 ;;
    esac

    # What qemu-tool-action's GPU step installs, the way it installs
    # it: the discovery blob, which belongs to the rocjitsu build
    # serving the device, and whichever of the others the guest's
    # driver package does not carry.
    if [ "${st}" = nofirmware ]; then
        if [ ! -s "${fw}" ]; then
            GPU_NOTE="no firmware in the guest and no ${fw##*/} beside this script"
            return 1
        fi
        tmp=$(mktemp -d)
        if ! tar -xf "${fw}" -C "${tmp}" || [ ! -s "${tmp}/ip_discovery.bin" ]; then
            GPU_NOTE="${fw##*/} holds no ip_discovery.bin"
            rm -rf "${tmp}"
            return 1
        fi
        sudo -n install -d -m 0755 /lib/firmware/amdgpu
        for f in "${tmp}"/*.bin; do
            n=$(basename "${f}")
            if [ "${n}" = ip_discovery.bin ]; then
                sudo -n install -o root -g root -m 0644 "${f}" "/lib/firmware/amdgpu/${n}"
            elif [ ! -e "/lib/firmware/updates/amdgpu/${n}" ] \
                && [ ! -e "/lib/firmware/updates/amdgpu/${n}.xz" ]; then
                sudo -n install -D -o root -g root -m 0644 "${f}" \
                    "/lib/firmware/updates/amdgpu/${n}"
            fi
        done
        rm -rf "${tmp}"
    fi

    mine="${OUT}/amdgpu-probe"
    sed -E "s/^(  vramlimit=)[0-9]+$/\1${VRAM_MB}/" "${PROBE}" > "${mine}"
    if ! grep -qx "  vramlimit=${VRAM_MB}" "${mine}"; then
        GPU_NOTE="the image's amdgpu-probe has no vramlimit line to change"
        return 1
    fi
    as_root bash "${mine}" > "${OUT}/gpu.log" 2>&1 || true
    for _ in $(seq 1 40); do
        if [ "$(cat /sys/class/kfd/kfd/topology/nodes/*/name 2> /dev/null | grep -c .)" -ge 1 ]; then
            GPU_NOTE="loaded here with vramlimit=${VRAM_MB}"
            return 0
        fi
        sleep 3
    done
    GPU_NOTE="no GPU in the KFD topology 120s after the probe: $(tail -n 1 "${OUT}/gpu.log")"
    return 1
}

stage_install() {
    begin install
    local t0 t1 log purelib
    t0=$(now)
    log="${OUT}/install.log"
    : > "${log}"

    if gpu_up; then
        check pass "emulated GPU" "${GPU_NOTE}, $(( $(vram_bytes) >> 20 )) MB of VRAM"
    else
        check fail "emulated GPU" "${GPU_NOTE}"
        metric seconds "$(since "${t0}")"
        return
    fi

    # The guest image has the ROCm runtime but not the per-architecture
    # half of it, which is where the libraries torch links against
    # live. A stale package list is not worth failing on: the install
    # below says so if the package cannot be found.
    apt update -q >> "${log}" 2>&1 || true
    if apt install -y -q --no-install-recommends \
            "amdrocm-core${ROCM_SERIES}-${ARCH}" >> "${log}" 2>&1; then
        check pass "ROCm runtime" "amdrocm-core${ROCM_SERIES}-${ARCH}"
    else
        check fail "ROCm runtime" "$(tail -n 1 "${log}")"
        metric seconds "$(since "${t0}")"
        return
    fi

    # uv, for the interpreter as much as the install: the wheels are
    # cp314, and uv fetches a 3.14 when the guest has none.
    if ! command -v uv > /dev/null 2>&1; then
        pipx install uv >> "${log}" 2>&1 || true
        export PATH="${HOME}/.local/bin:${PATH}"
    fi
    if ! command -v uv > /dev/null 2>&1; then
        check fail "uv" "not in the guest image, and pipx could not install it"
        metric seconds "$(since "${t0}")"
        return
    fi

    # --index-strategy: uv takes each name from the first index that
    # lists it and looks no further, and torch, vllm and nixl are names
    # PyPI lists too. The metapackage pins each of ours exactly, with a
    # local version PyPI cannot match, so considering every index can
    # only ever satisfy those pins from ours.
    t1=$(now)
    # --allow-existing: a second run in one guest finds the first
    # one's venv, and uv refuses to create over it.
    if uv venv -q --allow-existing --python 3.14 "${VENV}" >> "${log}" 2>&1 \
        && uv pip install --python "${VENV}/bin/python" \
            --index-url "${INDEX_URL}" \
            --extra-index-url https://pypi.org/simple \
            --index-strategy unsafe-best-match \
            "rocm-torch[device-${ARCH}]" >> "${log}" 2>&1; then
        check pass "pip install rocm-torch[device-${ARCH}]" \
            "$(grep -c '^ + ' "${log}") packages in $(since "${t1}")s"
    else
        check fail "pip install rocm-torch[device-${ARCH}]" \
            "$(grep -m1 -i 'error' "${log}" || tail -n 1 "${log}")"
        metric seconds "$(since "${t0}")"
        return
    fi

    # vLLM's ROCm platform layer imports amdsmi to enumerate devices.
    # The runtime ships it as a bare directory with no packaging,
    # outside any site-packages, so it is put on the path here, as
    # docker/Dockerfile.vllm does for the serving image.
    purelib=$("${VENV}/bin/python" -c \
        'import sysconfig; print(sysconfig.get_paths()["purelib"])')
    if [ -d /opt/rocm/share/amd_smi ]; then
        printf '/opt/rocm/share/amd_smi\n' > "${purelib}/rocm-amdsmi.pth"
    fi

    # The platform shim; see serving/vm-platform/rocm_bake_vm/__init__.py.
    if uv pip install --python "${VENV}/bin/python" --no-deps \
            "${HERE}/vm-platform" >> "${log}" 2>&1; then
        check pass "platform shim" "rocm-bake-vm-platform"
    else
        check fail "platform shim" "$(tail -n 1 "${log}")"
    fi

    "${VENV}/bin/python" - > "${OUT}/versions.json" 2> /dev/null << 'EOF'
import json
from importlib import metadata

out = {}
for name in ("rocm-torch", "torch", "torchvision", "triton", "amd-aiter",
             "nixl", "lmcache", "vllm"):
    try:
        out[name] = metadata.version(name)
    except metadata.PackageNotFoundError:
        pass
print(json.dumps(out))
EOF

    # Arithmetic, not is_available(): the card answering and the card
    # computing are different claims, and on an emulator the second is
    # the one that fails.
    if "${VENV}/bin/python" - > "${OUT}/guest.json" 2> "${OUT}/torch.err" << 'EOF'
import json

import torch

assert torch.cuda.is_available(), "torch sees no GPU"
a = torch.randn(64, 64)
on_card = (a.cuda() @ a.cuda()).cpu()
err = float((on_card - a @ a).abs().max())
assert err < 1e-2, f"a 64x64 GEMM on the card is {err} from the CPU's"
_, total = torch.cuda.mem_get_info()
print(json.dumps({"gpu": torch.cuda.get_device_name(0),
                  "vram_mb": total // 2 ** 20}))
EOF
    then
        check pass "torch computes on the card" "$(flat "$(cat "${OUT}/guest.json")")"
    else
        check fail "torch computes on the card" \
            "$(tail -n 1 "${OUT}/torch.err")"
        rm -f "${OUT}/guest.json"
    fi
    metric seconds "$(since "${t0}")"
}

# ─── the server, shared by the stages that need one ──────────────
#
# Each stage starts its own and stops it again, rather than one server
# for the run: a stage that cannot start the engine then fails alone
# instead of taking every stage after it, and the page says which.
SERVE_PID=""

# serve_up <log> [extra vllm args...] -> 0 once /health answers.
#
# Up to SERVE_ATTEMPTS engines, each given STARTUP_TIMEOUT. A stuck
# one is killed and the next tried; a crashed one is not, because an
# engine that exits has said why and retrying would only bury it.
# Each failed attempt's log is kept beside the live one as
# <log>.attempt<n>, so a run that needed a retry can still be read.
SERVE_ATTEMPT=0
# Why the last attempt failed: stuck (no /health, still running) or
# exited. Read by the stages, because serve_down has cleared SERVE_PID
# by the time they look and a dead pid reads as "exited" either way.
SERVE_FAIL=""
serve_up() {
    local log="$1" n
    shift
    SERVE_FAIL=""
    for n in $(seq 1 "${SERVE_ATTEMPTS}"); do
        SERVE_ATTEMPT="${n}"
        if [ "${n}" -gt 1 ]; then
            mv -f "${log}" "${log}.attempt$(( n - 1 ))" 2> /dev/null || true
            echo "  engine did not answer in ${STARTUP_TIMEOUT}s; attempt ${n} of ${SERVE_ATTEMPTS}"
        fi
        serve_once "${log}" "$@"
        case $? in
            0) SERVE_FAIL=""; return 0 ;;
            # Exited on its own: errors_in has the reason, so stop.
            2) SERVE_FAIL="exited"; return 1 ;;
            *) SERVE_FAIL="stuck" ;;
        esac
        serve_down
    done
    return 1
}

# serve_once <log> [args...] -> 0 healthy, 1 stuck, 2 exited
serve_once() {
    local log="$1" deadline
    shift
    local extra=() kv=() attn=()
    read -r -a extra <<< "${VLLM_EXTRA_ARGS:-}"
    extensible_kv || kv=(--disable-extensible-kv-cache)
    [ "${ATTN_BACKEND}" = auto ] || attn=(--attention-backend "${ATTN_BACKEND}")

    # ATOM_DISABLE_VLLM_PLUGIN: the metapackage installs ATOM, whose
    #   vLLM plugin ships disabled in our own image for the reasons in
    #   docs/architecture/atom-vllm-skew.md. A pip install has no ENV.
    # ROCM_BAKE_VM_PLATFORM: arms the shim installed above.
    # One sequence, a short context and eager mode: every kernel the
    #   card runs is interpreted, so graph capture and a second
    #   sequence are minutes this cannot spend.
    # --disable-extensible-kv-cache, on a card too small for it. vLLM
    #   turns that cache on by default since 0.34, and it keeps a
    #   margin free whose floor on ROCm is 3 GiB
    #   (KV_CACHE_MARGIN_FLOOR_BYTES in v1/worker/extensible_kv_cache.py).
    #   On the 1 GiB the guest image loads the driver with, the cache
    #   is given nothing: two hosted runs loaded the model, warmed up
    #   and stopped on "No available memory for the cache blocks", at
    #   utilisation 1.0 and at 0.8 alike. On 4 GiB it is left on and
    #   vLLM reports "Available KV cache memory: 2.9 GiB". (The release
    #   notes spell the flag --no-enable-...; `vllm serve --help=all`
    #   lists this one.)
    # --gpu-memory-utilization: named either way. With that cache off
    #   the default is 0.92, and 0.12 GiB of a 1 GiB card is taken
    #   before vLLM starts, so the engine refuses at startup with "free
    #   memory (0.88/1.0 GiB) is less than desired".
    # --attention-backend, because the one vLLM picks cannot prefill
    #   this model. On ROCm with AITER installed v0.35.0 selects
    #   ROCM_AITER_UNIFIED_ATTN, with a KV connector or without one.
    #   AITER's gfx1250 prefill kernel is a gluon kernel that does
    #   gl.arange(0, HEAD_SIZE_Q), and tinyllama-15M's head size is 48:
    #
    #       aiter/ops/triton/attention/unified_attention.py, in
    #       _unified_attention_kernel_2d_gfx1250
    #       triton.compiler.errors.CompilationError: at 176:13
    #       Shape element 0 must be a power of 2
    #
    #   How soon it bites depends on the card. With the extensible KV
    #   cache off, a four-token prompt never reaches that kernel and
    #   200 words do: the engine dies on the first long request and
    #   answers 500 from then on. With it on, sizing the cache is a
    #   warmup of real prefills (run_kv_cache_sizing_warmup), so the
    #   engine dies before /health and serves nothing at all. Measured
    #   against AITER 0.1.32 on 2026-12-16 and -17; on v0.34.0 it took
    #   a connector to select this backend. VLLM_ROCM_USE_AITER_MHA=0
    #   does not help: it gates ROCM_AITER_FA, a different backend.
    #
    #   A real bug in what the wheels serve on this card with a head
    #   size that is not a power of two, and not worked around by
    #   changing the model. TRITON_ATTN is named so that the stages
    #   can test what they are for; ATTN_BACKEND=auto shows the bug.
    # VLLM_SERVER_DEV_MODE: exposes /reset_prefix_cache, which the
    #   lmcache stage needs to empty VRAM between its two requests.
    #   Without it vLLM answers the second from its own prefix cache
    #   and LMCache is never asked -- which reads as "stored but
    #   served none". See the same note in serving/docker-compose.yml.
    #
    # setsid, so the engine process vLLM starts can be stopped with it.
    ATOM_DISABLE_VLLM_PLUGIN=1 ROCM_BAKE_VM_PLATFORM=1 \
    VLLM_SERVER_DEV_MODE=1 \
    PYTHONFAULTHANDLER=1 HF_HOME="${HOME}/hf" \
        setsid nohup "${VENV}/bin/vllm" serve "${MODEL}" \
            --host 127.0.0.1 --port "${PORT}" \
            --max-model-len "${CTX}" --max-num-batched-tokens "${CTX}" \
            --max-num-seqs 1 --enforce-eager --dtype float16 \
            "${kv[@]}" "${attn[@]}" \
            --gpu-memory-utilization "${GPU_UTIL}" \
            "$@" "${extra[@]}" > "${log}" 2>&1 &
    SERVE_PID=$!

    deadline=$((SECONDS + STARTUP_TIMEOUT))
    while :; do
        curl -fsS -m 5 "http://127.0.0.1:${PORT}/health" > /dev/null 2>&1 \
            && return 0
        kill -0 "${SERVE_PID}" 2> /dev/null || return 2
        [ "${SECONDS}" -lt "${deadline}" ] || return 1
        sleep 10
    done
}

# The whole session, then without asking: a server that would not
# start is often one that will not stop either.
serve_down() {
    [ -n "${SERVE_PID}" ] || return 0
    kill -TERM -- "-${SERVE_PID}" 2> /dev/null \
        || kill -TERM "${SERVE_PID}" 2> /dev/null || true
    for _ in $(seq 1 30); do
        kill -0 "${SERVE_PID}" 2> /dev/null || break
        sleep 1
    done
    kill -KILL -- "-${SERVE_PID}" 2> /dev/null || true
    # Reaped here rather than asynchronously, or bash announces the
    # kill by printing the whole `vllm serve` command line into the
    # middle of the stage output.
    wait "${SERVE_PID}" 2> /dev/null || true
    SERVE_PID=""
}

stage_vllm() {
    begin vllm
    local t0 t1 up="" body n dt
    t0=$(now)

    if serve_up "${OUT}/vllm.log"; then
        up=1
    fi

    if [ -n "${up}" ]; then
        local note=""
        [ "${SERVE_ATTEMPT}" -gt 1 ] \
            && note=", on engine ${SERVE_ATTEMPT} of ${SERVE_ATTEMPTS}"
        metric startup_s "$(since "${t0}")"
        metric serve_attempts "${SERVE_ATTEMPT}"
        check pass "/health" "after $(since "${t0}")s${note}"

        t1=$(now)
        body=$(curl -fsS -m "${REQUEST_TIMEOUT}" \
            "http://127.0.0.1:${PORT}/v1/completions" \
            -H 'Content-Type: application/json' \
            -d "{\"model\": \"${MODEL}\", \"prompt\": \"Once upon a time\", \"max_tokens\": 16, \"temperature\": 0}" \
            2> "${OUT}/completion.err")
        dt=$(since "${t1}")
        printf '%s\n' "${body}" > "${OUT}/completion.json"
        n=$(python3 -c \
            'import json, sys; print(json.load(sys.stdin)["usage"]["completion_tokens"])' \
            < "${OUT}/completion.json" 2> /dev/null || echo 0)
        if [ "${n:-0}" -gt 0 ]; then
            check pass "completion" "${n} tokens in ${dt}s"
            # End to end, so the short prompt's prefill is in it.
            metric decode_tps "$(awk -v n="${n}" -v s="${dt}" \
                'BEGIN { printf "%.3f", (s > 0) ? n / s : 0 }')"
        else
            check fail "completion" \
                "$(cat "${OUT}/completion.err" "${OUT}/completion.json" 2> /dev/null)"
        fi
    elif [ "${SERVE_FAIL}" = stuck ]; then
        body=$(errors_in "${OUT}/vllm.log" | head -n 1)
        check fail "/health" "${SERVE_ATTEMPTS} engine(s), each stuck past ${STARTUP_TIMEOUT}s: ${body:-no error logged, so the guest-side translator hang}"
    else
        check fail "/health" "server exited after $(since "${t0}")s: $(errors_in "${OUT}/vllm.log" | head -n 1)"
    fi

    serve_down
    metric seconds "$(since "${t0}")"

    quiet_log "${OUT}/vllm.log"
    # The cause of a failed start is in the server's log and nowhere
    # else, and the step log is the first place anyone looks.
    if failed vllm; then
        echo "  --- errors in vllm.log, first raised first ---"
        errors_in "${OUT}/vllm.log" | sed 's/^/  /'
    fi
}

# A prefix no previous run has seen. A fixed one would already be in
# the store from the run before, so the "cold" request would be warm
# and the comparison would show nothing. Prose-shaped, because a
# tokenizer turns random characters into far more tokens than words
# and the prompt length would stop being predictable.
new_prefix() {
    "${VENV}/bin/python" - "${PREFIX_WORDS}" << 'EOF'
import random
import string
import sys

words = ["cache", "tensor", "kernel", "stream", "block", "offload",
         "prefix", "token", "layer", "device", "memory", "engine"]
tag = "".join(random.choices(string.ascii_lowercase, k=8))
print(f"Document {tag}. " + " ".join(random.choices(words, k=int(sys.argv[1]))))
EOF
}

# One completion, max_tokens=1, timed. Decode then rounds to nothing
# and what is measured is almost entirely prefill -- the only part a
# KV cache can make cheaper.
#
# Results come back in globals rather than on stdout. A $(timed_prefill)
# would run the whole thing in a subshell, where the HTTP status it
# records is set and then thrown away with that subshell -- which it
# did, until `set -u` caught the empty variable in the caller.
PREFILL_CODE=""
PREFILL_SECONDS=""
timed_prefill() {
    local t0
    t0=$(now)
    PREFILL_CODE=$(curl -s -o "${OUT}/lmcache-reply.json" -w '%{http_code}' \
        -m "${REQUEST_TIMEOUT}" "http://127.0.0.1:${PORT}/v1/completions" \
        -H 'Content-Type: application/json' \
        --data-binary @- << EOF
{"model": "${MODEL}", "prompt": $(printf '%s' "$1" | "${VENV}/bin/python" -c 'import json,sys; print(json.dumps(sys.stdin.read()))'), "max_tokens": 1, "temperature": 0}
EOF
    )
    PREFILL_SECONDS=$(since "${t0}")
}

# ─── the cache server, shared by the stages that put one behind vLLM ─
CACHE_PID=""
# ", locked" once the L1 arena is, for the check's detail.
CACHE_LOCKED=""
# How the connector was last told to hand the KV cache over, in words.
CACHE_VMM=""

# cache_up <log> [lmcache args...] -> 0 once /healthcheck answers.
cache_up() {
    local log="$1" mlock=()
    shift
    add_nixl_libs

    # The MP server first: vLLM's connector dials it at engine start
    # and the engine does not come up without it.
    #
    # L1 only unless the caller adds an --l2-adapter: the lmcache stage
    # is the serving stack's KV_TIER=cpu, and the nixl-* stages add one.
    #
    # --transport grpc: the default from LMCache v0.5.9, which
    #   deprecates zmq. The connector's host below is grpc:// to match;
    #   the URL scheme is what picks the client, so the two ends have
    #   to agree.
    # --l1-mlock: the L1 arena is the server's own memory, pinned for
    #   the GPU, so HSA_USERPTR_FOR_PAGED_MEM does not reach it and
    #   compaction can still migrate it -- which evicts the server's
    #   queues, and a server that is waiting on the device then does
    #   not come back; see the note at the top of this file. Locked,
    #   and with compact_unevictable_allowed off, compaction leaves it
    #   alone.
    #   The server refuses the flag unless the sysctl is 0.
    CACHE_LOCKED=""
    if sudo -n sysctl -q -w vm.compact_unevictable_allowed=0 > /dev/null 2>&1; then
        mlock=(--l1-mlock)
        CACHE_LOCKED=", locked"
    else
        echo "  could not set vm.compact_unevictable_allowed; L1 is left movable"
    fi
    HSA_ENABLE_IPC_MODE_LEGACY=1 \
        setsid nohup "${VENV}/bin/lmcache" server \
            --host 127.0.0.1 --port "${LMCACHE_PORT}" \
            --l1-size-gb "${L1_SIZE_GB}" \
            --chunk-size "${CHUNK_SIZE}" \
            --transport grpc \
            --supported-transfer-mode lmcache_driven \
            --eviction-policy LRU "${mlock[@]}" "$@" > "${log}" 2>&1 &
    CACHE_PID=$!

    for _ in $(seq 1 30); do
        curl -fsS -m 5 "http://127.0.0.1:${LMCACHE_API_PORT}/healthcheck" \
            > /dev/null 2>&1 && return 0
        kill -0 "${CACHE_PID}" 2> /dev/null || return 1
        sleep 5
    done
    return 1
}

# Asked first, because a server that is told to stop can finish what
# it still owes its L2; then not asked. Reaped here for the reason
# serve_down gives.
cache_down() {
    [ -n "${CACHE_PID}" ] || return 0
    kill -TERM -- "-${CACHE_PID}" 2> /dev/null || true
    for _ in $(seq 1 15); do
        kill -0 "${CACHE_PID}" 2> /dev/null || break
        sleep 1
    done
    kill -KILL -- "-${CACHE_PID}" 2> /dev/null || true
    wait "${CACHE_PID}" 2> /dev/null || true
    CACHE_PID=""
}

# cached_engine_up <log> -> serve_up, with the MP connector.
cached_engine_up() {
    # lmcache.mp.use_vmm_api, which is how the KV cache reaches the
    # cache server. True exports it by file descriptor, as
    # serving/docker-compose.yml does since vLLM v0.35.0; vLLM does
    # that only from its extensible KV cache, so true goes with a card
    # that cache fits on. Asked for it with the cache off, v0.35.0
    # stops on VllmConfig before it serves:
    #
    #     enable_extensible_kv_cache: a KV connector (e.g.
    #     LMCacheMPConnector with lmcache.mp.use_vmm_api) imports the
    #     KV cache through POSIX file descriptors, which needs it, but
    #     it is disabled.
    #
    # False makes the connector hand over a HIP IPC handle instead,
    # the path the serving stack ran until v0.35.0. Both pass here:
    # false on the 1 GiB card on 2026-12-16, true on 4 GiB the day
    # after, where LMCache logs "use_vmm_api = True" and "fd channel
    # listening". HSA_ENABLE_IPC_MODE_LEGACY is set for both, because
    # the events lmcache_driven waits on are HIP IPC either way.
    local vmm="${USE_VMM_API}"
    if [ "${vmm}" = auto ]; then
        vmm=false
        extensible_kv && vmm=true
    fi
    CACHE_VMM="by HIP IPC handle"
    [ "${vmm}" = true ] && CACHE_VMM="by file descriptor"
    HSA_ENABLE_IPC_MODE_LEGACY=1 serve_up "$1" \
        --disable-hybrid-kv-cache-manager \
        --kv-transfer-config \
        "{\"kv_connector\":\"LMCacheMPConnector\",\"kv_role\":\"kv_both\",\"kv_connector_extra_config\":{\"lmcache.mp.host\":\"grpc://127.0.0.1\",\"lmcache.mp.port\":${LMCACHE_PORT},\"lmcache.mp.use_vmm_api\":${vmm}}}"
}

# How a stage that could not get its cache server or its engine ends.
# stage_abort <check name> <log the reason is in>
stage_abort() {
    local body
    body=$(errors_in "$2" | head -n 1)
    if [ "$1" = "lmcache server" ]; then
        check fail "$1" "no healthcheck: ${body:-nothing logged}"
    else
        check fail "$1" \
            "${body:-${SERVE_ATTEMPTS} engine(s), each stuck past ${STARTUP_TIMEOUT}s}"
    fi
    serve_down
    cache_down
    quiet_log "$2"
}

stage_lmcache() {
    begin lmcache
    local t0 prefix cold warm hits_before hits_after reset stored got nokey
    t0=$(now)

    if cache_up "${OUT}/lmcache.log"; then
        check pass "lmcache server" "grpc :${LMCACHE_PORT}, chunk ${CHUNK_SIZE}, L1 ${L1_SIZE_GB}GB${CACHE_LOCKED}"
    else
        stage_abort "lmcache server" "${OUT}/lmcache.log"
        metric seconds "$(since "${t0}")"
        return
    fi

    if cached_engine_up "${OUT}/vllm-lmcache.log"; then
        metric startup_s "$(since "${t0}")"
        check pass "vLLM with the MP connector" "/health after $(since "${t0}")s, KV ${CACHE_VMM}"
    else
        stage_abort "vLLM with the MP connector" "${OUT}/vllm-lmcache.log"
        metric seconds "$(since "${t0}")"
        return
    fi

    prefix=$(new_prefix)
    timed_prefill "${prefix}"
    cold="${PREFILL_SECONDS}"
    if [ "${PREFILL_CODE}" = 200 ]; then
        check pass "first prefill" "${cold}s (stores the prefix)"
        metric computed_s "${cold}"
    else
        check fail "first prefill" \
            "HTTP ${PREFILL_CODE}: $(head -c 200 "${OUT}/lmcache-reply.json")"
    fi

    # Empty vLLM's own GPU prefix cache, or the second request is
    # served from VRAM and proves nothing about LMCache.
    #
    # Not before every block is free: vLLM will not reset while one is
    # in use, answers 200 all the same, and says so only in its log.
    # The second request is then vLLM's own hit and the stage reads
    # "stored but served none" against a working cache. The same wait
    # is in .builders/serve-test.sh, for the same reason.
    for _ in $(seq 1 30); do
        case "$(curl -fsS -m 10 "http://127.0.0.1:${PORT}/metrics" 2>/dev/null \
            | awk '/^vllm:kv_cache_usage_perc/ { print $2; exit }')" in
            0|0.0|"") break ;;
        esac
        sleep 2
    done
    hits_before=$(curl -fsS -m 10 "http://127.0.0.1:${PORT}/metrics" 2>/dev/null \
        | awk '/^vllm:prefix_cache_hits_total/ { print $2; exit }')
    if curl -fsS -m 30 -X POST "http://127.0.0.1:${PORT}/reset_prefix_cache" \
            -o /dev/null 2>/dev/null; then
        reset=yes
    else
        reset=no
    fi

    # Same prefix, different tail: the shared prefix is what should
    # come from the cache, and changing the tail proves the hit is a
    # real prefix match rather than a whole-response cache.
    timed_prefill "${prefix} Answer briefly."
    warm="${PREFILL_SECONDS}"
    hits_after=$(curl -fsS -m 10 "http://127.0.0.1:${PORT}/metrics" 2>/dev/null \
        | awk '/^vllm:prefix_cache_hits_total/ { print $2; exit }')
    [ "${PREFILL_CODE}" = 200 ] && metric cached_s "${warm}"

    if [ "${reset}" = yes ]; then
        check pass "/reset_prefix_cache" \
            "vLLM prefix hits ${hits_before:-?} -> ${hits_after:-?}"
    else
        check skip "/reset_prefix_cache" \
            "absent, so the timing below cannot be attributed to LMCache"
    fi

    serve_down
    cache_down

    # Ask LMCache, not the clock. The timing above can be moved by
    # vLLM's own caching; these lines are LMCache saying it stored the
    # blocks and gave them back. Both spellings of the store line,
    # because v0.5.8rc1 reworded v0.5.7's and matching only one is not
    # a missed line but a wrong answer -- see .builders/serve-test.sh.
    stored=$(grep -acE 'Stored [0-9]+ (of [0-9]+ requested )?tokens' \
        "${OUT}/lmcache.log" 2>/dev/null || true)
    got=$(grep -acE 'retained keys|Retrieved [0-9]+' \
        "${OUT}/lmcache.log" 2>/dev/null || true)
    nokey=$(grep -aci 'no lookup ipc key' "${OUT}/lmcache.log" 2>/dev/null || true)

    if [ "${stored:-0}" -gt 0 ] && [ "${got:-0}" -gt 0 ]; then
        check pass "LMCache stored and served" \
            "${stored} store(s), ${got} retrieve(s); prefill ${cold}s -> ${warm}s"
    elif [ "${stored:-0}" -gt 0 ]; then
        check fail "LMCache served nothing" \
            "${stored} store(s) and no retrieve: blocks went in and never came back"
    elif [ "${nokey:-0}" -gt 0 ]; then
        check fail "LMCache cached nothing" \
            "only 'no lookup ipc key' (${nokey}x) -- the LMCache#4419 signature"
    else
        check fail "LMCache cached nothing" \
            "no store line in its log; prefix may be shorter than one ${CHUNK_SIZE}-token chunk"
    fi

    quiet_log "${OUT}/vllm-lmcache.log"
    metric seconds "$(since "${t0}")"
}

# ─── the L2 tiers ────────────────────────────────────────────────
#
# One stage body for both, because the tier is the same and only the
# device under it differs: LMCache's nixl_native adapter writing files
# through NIXL's POSIX plugin, on a filesystem on the guest's own NVMe
# (nixl-nvme) or on a namespace a NIC's server exports over RDMA
# (nixl-nvmeof).
#
# The proof is a restart. L1 is the server's memory, so a new server
# has none of it, and a new engine has no prefix cache: a prefix that
# comes back after both were replaced can only have come off the
# device. The read-back's own log says which tier answered --
# "3/3 retained keys (0 L1, 3 L2)" -- and that line is the verdict.
#
# nixl_native and not the other two NIXL adapters: it survives a
# restart, as nixl_store does not (AGENTS.md, Serving), and it needs
# no pool sized in advance.

# The block device of the first controller on <transport> whose model
# starts <model>. The model is checked because the caller is about to
# put a filesystem on what this prints: run by mistake on a machine
# with a drive of its own, it finds nothing.
l2_device() {
    local c
    for c in /sys/class/nvme/nvme*; do
        [ -r "${c}/transport" ] || continue
        [ "$(cat "${c}/transport")" = "$1" ] || continue
        case "$(cat "${c}/model" 2> /dev/null)" in
            "$2"*) ;;
            *) continue ;;
        esac
        [ -b "/dev/$(basename "${c}")n1" ] || continue
        printf '/dev/%sn1\n' "$(basename "${c}")"
        return 0
    done
    return 1
}

# The fabrics namespace. serving/vm-fleet.xml's second NIC is not a
# network card but an NVMe-oF target inside the NIC's server, at
# 192.168.200.1:4420. The guest image gives that NIC a mesh address
# like any other, and nothing answers there, so it is given one on the
# target's subnet. The target answers no ARP either: without the
# neighbour entry `nvme connect` fails with "rdma connection
# establishment failed (-104)". Address, link address and NQN are the
# server's defaults, as qemu-minimal's rocm_xio_setup role has them.
NVMEOF_NIC="${NVMEOF_NIC:-rocm-ernic1}"
NVMEOF_ADDR="${NVMEOF_ADDR:-192.168.200.1}"
nvmeof_connect() {
    l2_device rdma "rocm-ernic" > /dev/null && return 0
    sudo -n modprobe nvme-fabrics \
        && sudo -n modprobe nvme-rdma \
        && sudo -n ip link set "${NVMEOF_NIC}" up \
        && sudo -n ip addr replace 192.168.200.10/24 dev "${NVMEOF_NIC}" \
        && sudo -n ip neigh replace "${NVMEOF_ADDR}" lladdr 02:00:00:00:c0:01 \
            dev "${NVMEOF_NIC}" nud permanent \
        && sudo -n nvme connect -t rdma -a "${NVMEOF_ADDR}" -s 4420 -n nvmet-test \
        || return 1
    for _ in $(seq 1 10); do
        l2_device rdma "rocm-ernic" > /dev/null && return 0
        sleep 1
    done
    return 1
}

# l2_mount <device> <mountpoint> -> a filesystem of this user's on it
l2_mount() {
    mountpoint -q "$2" && return 0
    # nodiscard: a discard of the whole device is the slow part of a
    # mkfs on a namespace an emulator serves, and it frees nothing.
    sudo -n mkfs.ext4 -q -F -E nodiscard "$1" \
        && sudo -n mkdir -p "$2" \
        && sudo -n mount "$1" "$2" \
        && sudo -n chown "$(id -u):$(id -g)" "$2"
}

# stage_l2 <stage> <transport> <model> <what the device is>
stage_l2() {
    local stage="$1" transport="$2" model="$3" what="$4"
    begin "${stage}"
    local t0 t1 dev mnt store l2 prefix cold warm files size tiers n1 n2 got
    t0=$(now)
    mnt="/mnt/kv-${stage}"
    store="${mnt}/nixl-native"
    : > "${OUT}/${stage}-device.log"

    if [ "${transport}" = rdma ] && ! nvmeof_connect >> "${OUT}/${stage}-device.log" 2>&1; then
        check fail "${what}" \
            "nvme connect to ${NVMEOF_ADDR}:4420 over ${NVMEOF_NIC}: $(tail -n 1 "${OUT}/${stage}-device.log")"
        metric seconds "$(since "${t0}")"
        return
    fi
    if dev=$(l2_device "${transport}" "${model}") \
        && l2_mount "${dev}" "${mnt}" >> "${OUT}/${stage}-device.log" 2>&1 \
        && mkdir -p "${store}"; then
        check pass "${what}" \
            "${dev}, $(lsblk -dn -o SIZE "${dev}" | tr -d ' '), ext4 at ${mnt}"
    else
        check fail "${what}" \
            "${dev:-no ${transport} controller whose model starts \"${model}\"} $(tail -n 1 "${OUT}/${stage}-device.log")"
        metric seconds "$(since "${t0}")"
        return
    fi

    # use_direct_io false, as serving/docker-compose.yml has it.
    # max_capacity_gb is the adapter's own ceiling and not a
    # reservation; one long prompt on this model is about a megabyte.
    l2="{\"type\":\"nixl_native\",\"backend\":\"POSIX\",\"backend_params\":{\"file_path\":\"${store}\",\"use_direct_io\":\"false\"},\"max_capacity_gb\":1}"

    # ── store ──
    if cache_up "${OUT}/lmcache-${stage}.store.log" \
            --l2-store-policy=default "--l2-adapter=${l2}"; then
        check pass "lmcache server" \
            "nixl_native over NIXL's POSIX plugin, L1 ${L1_SIZE_GB}GB${CACHE_LOCKED}"
    else
        stage_abort "lmcache server" "${OUT}/lmcache-${stage}.store.log"
        metric seconds "$(since "${t0}")"
        return
    fi
    if cached_engine_up "${OUT}/vllm-${stage}.store.log"; then
        metric startup_s "$(since "${t0}")"
        check pass "vLLM with the MP connector" "/health after $(since "${t0}")s, KV ${CACHE_VMM}"
    else
        stage_abort "vLLM with the MP connector" "${OUT}/vllm-${stage}.store.log"
        metric seconds "$(since "${t0}")"
        return
    fi

    prefix=$(new_prefix)
    timed_prefill "${prefix}"
    cold="${PREFILL_SECONDS}"
    if [ "${PREFILL_CODE}" = 200 ]; then
        check pass "first prefill" "${cold}s (stores the prefix)"
        metric computed_s "${cold}"
    else
        check fail "first prefill" \
            "HTTP ${PREFILL_CODE}: $(head -c 200 "${OUT}/lmcache-reply.json")"
    fi

    # L2 is fed through L1 and after it, so the store's answer is not
    # the device's. Wait for the files, and for their number to stop
    # moving, before taking the server away from under the write.
    # Newer than the stage, so that a second run in one guest does not
    # count the first one's.
    files=0
    for _ in $(seq 1 30); do
        n1=$(find "${store}" -type f -name '*.data' \
            -newer "${OUT}/${stage}-device.log" 2> /dev/null | wc -l)
        [ "${n1}" -gt 0 ] && [ "${n1}" = "${files}" ] && break
        files="${n1}"
        sleep 2
    done
    serve_down
    cache_down
    quiet_log "${OUT}/vllm-${stage}.store.log"
    sync
    size=$(du -sh "${store}" 2> /dev/null | cut -f1)
    if [ "${files}" -gt 0 ]; then
        check pass "blocks on the device" "${files} file(s), ${size}, under ${store}"
    else
        check fail "blocks on the device" \
            "nothing under ${store}: $(errors_in "${OUT}/lmcache-${stage}.store.log" | head -n 1)"
        metric seconds "$(since "${t0}")"
        return
    fi

    # ── read back, with both processes new ──
    t1=$(now)
    if ! cache_up "${OUT}/lmcache-${stage}.read.log" \
            --l2-store-policy=default "--l2-adapter=${l2}"; then
        stage_abort "lmcache server" "${OUT}/lmcache-${stage}.read.log"
        metric seconds "$(since "${t0}")"
        return
    fi
    if cached_engine_up "${OUT}/vllm-${stage}.read.log"; then
        check pass "both restarted on the same store" "/health after $(since "${t1}")s"
    else
        stage_abort "both restarted on the same store" "${OUT}/vllm-${stage}.read.log"
        metric seconds "$(since "${t0}")"
        return
    fi

    timed_prefill "${prefix} Answer briefly."
    warm="${PREFILL_SECONDS}"
    [ "${PREFILL_CODE}" = 200 ] && metric cached_s "${warm}"
    serve_down
    cache_down
    quiet_log "${OUT}/vllm-${stage}.read.log"

    # "(0 L1, 3 L2)", from the last prefetch the new server answered.
    tiers=$(grep -aoE '\([0-9]+ L1, [0-9]+ L2\)' \
        "${OUT}/lmcache-${stage}.read.log" 2> /dev/null | tail -n 1)
    n1=$(printf '%s' "${tiers}" | sed -nE 's/^\(([0-9]+) L1.*/\1/p')
    n2=$(printf '%s' "${tiers}" | sed -nE 's/.* ([0-9]+) L2\)$/\1/p')
    got=$(grep -acE 'Retrieved [0-9]+' \
        "${OUT}/lmcache-${stage}.read.log" 2> /dev/null || true)
    if [ "${PREFILL_CODE}" != 200 ]; then
        check fail "second prefill" \
            "HTTP ${PREFILL_CODE}: $(head -c 200 "${OUT}/lmcache-reply.json")"
    elif [ "${n2:-0}" -gt 0 ] && [ "${got:-0}" -gt 0 ]; then
        check pass "served from L2 after the restart" \
            "${n2} chunk(s) from L2, ${n1:-0} from L1; prefill ${cold}s -> ${warm}s"
    elif [ "${got:-0}" -gt 0 ]; then
        check fail "served, but not from L2" \
            "${tiers:-no tier line}: a restarted server has no L1 to serve from"
    else
        check fail "nothing came back from L2" \
            "${files} file(s) on the device and no retrieve: $(errors_in "${OUT}/lmcache-${stage}.read.log" | head -n 1)"
    fi
    metric seconds "$(since "${t0}")"
}

if wanted install; then
    stage_install
else
    skip_stage install "not selected"
fi

if ! wanted vllm; then
    skip_stage vllm "not selected"
elif failed install || [ ! -x "${VENV}/bin/vllm" ]; then
    skip_stage vllm "not run" "the install stage left no vllm to start"
else
    stage_vllm
fi

if ! wanted lmcache; then
    skip_stage lmcache "not selected"
elif failed install || [ ! -x "${VENV}/bin/lmcache" ]; then
    skip_stage lmcache "not run" "the install stage left no lmcache to start"
else
    stage_lmcache
fi

# The model strings are the emulated devices': QEMU's own NVMe, and
# the namespace rocm-ernic's server exports.
for s in nixl-nvme nixl-nvmeof; do
    if ! wanted "${s}"; then
        skip_stage "${s}" "not selected"
    elif failed install || [ ! -x "${VENV}/bin/lmcache" ]; then
        skip_stage "${s}" "not run" "the install stage left no lmcache to start"
    elif [ "${s}" = nixl-nvme ]; then
        stage_l2 "${s}" pcie "QEMU NVMe" "the guest's NVMe"
    else
        stage_l2 "${s}" rdma "rocm-ernic" "an NVMe-oF namespace over RDMA"
    fi
done

say "summary"
ALL_STAGES="${ALL_STAGES}" ARCH="${ARCH}" INDEX_URL="${INDEX_URL}" \
MODEL="${MODEL}" KERNEL="$(uname -r)" VCPUS="$(nproc)" \
MEM_MB="$(free -m | awk '/^Mem:/ { print $2 }')" \
RUN_URL="${RUN_URL:-}" RUN_SHA="${RUN_SHA:-}" QEMU_TOOL="${QEMU_TOOL:-}" \
    python3 - "${OUT}" << 'EOF'
import json
import os
import sys

out = sys.argv[1]
env = os.environ


def load(name):
    try:
        with open(os.path.join(out, name)) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def number(text):
    for kind in (int, float):
        try:
            return kind(text)
        except ValueError:
            pass
    return text


def rows(stage, name):
    try:
        with open(os.path.join(out, "stages", stage, name)) as f:
            return [line.rstrip("\n").split("\t") for line in f if line.strip()]
    except OSError:
        return []


stages = []
for stage in env["ALL_STAGES"].split():
    checks = [{"result": r[0], "name": r[1], "detail": r[2] if len(r) > 2 else ""}
              for r in rows(stage, "checks.tsv")]
    seen = {c["result"] for c in checks}
    result = "fail" if "fail" in seen else "pass" if "pass" in seen else "skip"
    stages.append({
        "name": stage,
        "result": result,
        "metrics": {r[0]: number(r[1]) for r in rows(stage, "metrics.tsv")
                    if len(r) == 2},
        "checks": checks,
    })
    print(f"  {result:4} {stage}")

versions = load("versions.json")
guest = load("guest.json")
guest.update(kernel=env["KERNEL"], vcpus=number(env["VCPUS"]),
             mem_mb=number(env["MEM_MB"]))

summary = {
    "schema": 1,
    "arch": env["ARCH"],
    "rocm_torch": versions.pop("rocm-torch", None),
    "index": env["INDEX_URL"],
    "model": env["MODEL"],
    "guest": guest,
    "versions": versions,
    "qemu_tool": env["QEMU_TOOL"] or None,
    "run": {"url": env["RUN_URL"] or None, "sha": env["RUN_SHA"] or None},
    "stages": stages,
}
with open(os.path.join(out, "summary.json"), "w") as f:
    json.dump(summary, f, indent=2)
    f.write("\n")

sys.exit(1 if any(s["result"] == "fail" for s in stages) else 0)
EOF
