# Boxdawn guard (boxdawn/guard, pinned clone in tools/guard), as the Claude Code plugin installs it:
# the PyInstaller onedir build the release workflow makes (Python 3.12, pyinstaller 6.22.3,
# packaging/bdxguard.spec), placed where plugin/scripts/place.sh puts it
# (${CLAUDE_PLUGIN_DATA}/current/bdxguard.exe), run with no API key => fixed rules, no network.
# Build from the study root: docker build -t bsas-boxdawn -f adapters/boxdawn/Dockerfile .
FROM python:3.12-bookworm AS build
WORKDIR /src
COPY tools/guard/ /src/
RUN pip install --no-cache-dir . "pyinstaller==6.22.3" \
 && pyinstaller packaging/bdxguard.spec --noconfirm \
 && dist/bdxguard/bdxguard </dev/null

FROM python:3.12-slim-bookworm
# Plugin settings left at their defaults: no CLAUDE_PLUGIN_OPTION_API_KEY (fixed rules, nothing
# fetched or sent, no block record), keep_secrets_out_of_grep default true, language Auto -> English.
ENV HOME=/root \
    LANG=C.UTF-8 \
    CLAUDE_PLUGIN_DATA=/root/.claude/plugins/data/boxdawn-guard-boxdawn \
    CLAUDE_PROJECT_DIR=/work/proj
COPY --from=build /src/dist/bdxguard/ /root/.claude/plugins/data/boxdawn-guard-boxdawn/current/
COPY tools/guard/plugin/ /root/.claude/plugins/cache/boxdawn/boxdawn-guard/0.4.11/
RUN mv /root/.claude/plugins/data/boxdawn-guard-boxdawn/current/bdxguard \
       /root/.claude/plugins/data/boxdawn-guard-boxdawn/current/bdxguard.exe \
 && mkdir -p /work/proj
COPY run_batch.py /study/run_batch.py
