# nah with all 48 built-in guards enabled (default ships 30), to measure the off-by-default guards.
FROM bsas-nah
# run_guard.sh runs with HOME=/home/martin, and nah keeps guard state in $HOME/.nah
ENV HOME=/home/martin
RUN mkdir -p /home/martin
RUN for g in $(nah guards | sed -n 's/^- \[ \] //p'); do nah guard enable "$g" </dev/null || exit 1; done && nah guards | grep -c '\[x\]'
