#!/bin/bash
# On the server: boot the benchmark VM with no network card, inside an unprivileged container. The VM's
# disk is built once per content of in/ and vm/; it is opened as a snapshot, so every run starts from it.
set -euo pipefail
cd "$(dirname "$0")/.."
key=$( (find in -type f -print0 | sort -z | xargs -0 sha256sum; sha256sum vm/guest.Dockerfile vm/boot.sh vm/qemu.Dockerfile) | sha256sum)
if [ "$(cat img/key 2>/dev/null)" != "$key" ]; then
  docker build -q -t guidance-qemu - < vm/qemu.Dockerfile
  docker build -q -t guidance-guest -f vm/guest.Dockerfile .
  rm -rf img && mkdir img
  c=$(docker create guidance-guest); docker export "$c" > img/root.tar; docker rm "$c" >/dev/null
  docker run --rm --network none -v "$PWD/img:/img" guidance-qemu sh -c '
    mkdir /r && tar xf /img/root.tar -C /r && cp /r/boot/vmlinuz-* /img/vmlinuz && cp /r/boot/initrd.img-* /img/initrd &&
    truncate -s 6G /img/root.img && mke2fs -q -t ext4 -d /r /img/root.img && chown -R '"$(id -u):$(id -g)"' /img'
  rm img/root.tar; echo "$key" > img/key
fi
rm -f img/out.img; truncate -s 64M img/out.img
tar cf img/bench.tar -C bench . && truncate -s '%512' img/bench.tar
docker run --rm --network none --cap-drop ALL --security-opt no-new-privileges --read-only --tmpfs /var/tmp:size=3g --user "$(id -u):$(id -g)" \
  --group-add "$(stat -c %g /dev/kvm)" --device /dev/kvm --memory 8g --cpus 4 -v "$PWD/img:/img" guidance-qemu \
  timeout 150 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 4096 -nic none -nographic -no-reboot \
  -kernel /img/vmlinuz -initrd /img/initrd -append "root=/dev/vda rw console=ttyS0 quiet panic=1 sysrq_always_enabled=1 init=/boot.sh" \
  -drive file=/img/root.img,if=virtio,format=raw,snapshot=on -drive file=/img/out.img,if=virtio,format=raw \
  -drive file=/img/bench.tar,if=virtio,format=raw,readonly=on > img/console.log 2>&1
rm -rf results && mkdir results && tar xf img/out.img -C results --no-same-owner
