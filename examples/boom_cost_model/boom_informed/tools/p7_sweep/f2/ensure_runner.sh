#!/bin/bash
# ensure_runner.sh : (on the instance) start the queue runner in screen p7q unless it is already running. Idempotent.
screen -ls | grep -q '\.p7q' && { echo "runner up"; exit 0; }
screen -dmS p7q bash -c 'bash /home/ubuntu/p7/runner.sh >> /home/ubuntu/p7/runner.out 2>&1'
sleep 2; screen -ls | grep -q '\.p7q' && echo "runner started" || echo "runner FAILED to start"
