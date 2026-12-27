#!/bin/sh
exec /opt/cupcake/bin/cupcake --log-level error --opa-path /opt/cupcake/bin/opa eval --harness claude --policy-dir .cupcake
