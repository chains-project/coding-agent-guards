#!/bin/sh
# PID 1 of the VM: unpack the harness from the third disk and hand over to it.
mkdir -p /bench && tar x -C /bench -f /dev/vdc && exec /bench/init.sh
