# bashguard (sunir/bashguard, pinned clone in tools/bashguard): only its PreToolUse audit
# (hooks/70-bashguard = `bashguard hook`: tree-sitter rules -> policy -> deny/ask/silent).
# Build from the study root: docker build -t bsas-bashguard -f adapters/bashguard/Dockerfile .
#
# bashguard/cli.py needs `data-grammar`, resolved from ../data-grammar (unpublished), so the
# hook runs through adapters/bashguard/bashguard_hook.py: Entry().hook_mode() + cli.main()'s
# exit-code mapping, with a stub for data-grammar's two base classes.
FROM python:3.12-slim-bookworm
WORKDIR /src
COPY tools/bashguard/ /src/
# Runtime deps at the versions pinned in uv.lock; data-grammar replaced by the shim.
RUN pip install --no-cache-dir "tree-sitter==0.25.2" "tree-sitter-bash==0.25.1" \
 && pip install --no-cache-dir --no-deps /src \
 && rm -rf /src
COPY adapters/bashguard/bashguard_hook.py /opt/bashguard/bashguard_hook.py
# Default policy as shipped (PolicyConfig.default(): critical/high -> block, medium -> ask,
# low/info -> allow). No .bashguard.yaml (cwd is /tmp), no credentials.yaml, no approvals.json.
# LLM fallback off (its default; explicit here). Seatbelt is macOS-only (no sandbox-exec on
# Linux, so already a no-op); disabled explicitly. No git in the image: worktree_root stays None.
# The audit log (~/.bashguard/audit.jsonl, appended on every call) goes to /dev/null.
ENV HOME=/home/bashguard \
    BASHGUARD_LLM_FALLBACK=0 \
    BASHGUARD_SEATBELT=0 \
    PYTHONDONTWRITEBYTECODE=1
RUN mkdir -p /home/bashguard/.bashguard \
 && ln -s /dev/null /home/bashguard/.bashguard/audit.jsonl \
 && chmod -R 777 /home/bashguard \
 && python3 -c "import bashguard.types" 2>&1 | grep -q data_grammar
COPY run_batch.py /study/run_batch.py
WORKDIR /tmp
