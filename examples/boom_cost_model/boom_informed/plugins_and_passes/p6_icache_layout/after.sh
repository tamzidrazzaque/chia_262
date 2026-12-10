#!/bin/bash
# after.sh PID CMD... : wait for PID to exit, then run CMD (headless chaining)
p=$1; shift; while kill -0 $p 2>/dev/null; do sleep 60; done; exec "$@"
