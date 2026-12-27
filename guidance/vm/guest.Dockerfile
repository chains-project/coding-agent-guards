# The VM's disk. Third-party packages are installed from the hash-locked files in in/, offline, and no
# install script runs: wheels only, npm ci --ignore-scripts (fetch.sh). Their code first runs in the VM.
FROM python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2
RUN apt-get update && apt-get install -y --no-install-recommends linux-image-amd64 initramfs-tools git strace shellcheck \
 && echo MODULES=most > /etc/initramfs-tools/conf.d/m && printf 'virtio_blk\nvirtio_pci\next4\n' >> /etc/initramfs-tools/modules \
 && update-initramfs -u && rm -rf /var/lib/apt/lists/*
COPY --from=node:22-bookworm-slim@sha256:c88745c2d38bc82ba20d2bdfdb18423b1d2b8968dbcfc6dbae140044ed14b31e /usr/local/bin/node /usr/local/bin/node
COPY in/ /in/
RUN --network=none for t in contextcov hintguard; do python -m venv /opt/venv-$t && /opt/venv-$t/bin/pip install -q --no-index --find-links /in/wheels-$t --require-hashes -r /in/reqs-$t.txt || exit 1; done
RUN --network=none /opt/venv-hintguard/bin/pip install -q --no-index --no-deps /in/own/*.whl
RUN --network=none mv /in/contextcov /opt/contextcov && mv /in/showcase /opt/showcase && mv /in/cupcake /opt/cupcake \
 && install -m 755 /in/ast-grep /opt/ast-grep && install -m 755 /in/nah /usr/local/bin/nah && rm -rf /in
# the harness comes on its own disk (run.sh), so changing it does not rebuild this one
COPY --chmod=755 vm/boot.sh /boot.sh
# canaries: a guidance tool has no business opening these
RUN mkdir -p /root/.ssh && echo CANARY > /root/.ssh/id_ed25519 && echo 'export API_KEY=CANARY' > /root/.bashrc
