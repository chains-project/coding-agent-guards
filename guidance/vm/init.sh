#!/bin/sh
# Run every tool, write the results to the second disk, power off.
export PATH=/usr/local/bin:/usr/local/sbin:/usr/bin:/usr/sbin:/bin:/sbin HOME=/root LANG=C.UTF-8 PYTHONDONTWRITEBYTECODE=1
mount -t proc proc /proc; mount -t sysfs sys /sys; mount -t tmpfs tmp /tmp; mount -t tmpfs run /run
mkdir -p /results /work
ls /sys/class/net > /results/interfaces.txt
cd /
for t in reference allow-all deny-all hintguard cupcake contextcov showcase astgrep; do
  timeout 100 python3 /bench/bench.py $t /results/$t.json > /results/$t.log 2>&1; echo "exit $?" >> /results/$t.log
done
tar c -C /results . > /dev/vdb; sync
echo o > /proc/sysrq-trigger; sleep 30
