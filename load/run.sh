#!/bin/sh
# Runs a load test against the shop in Minikube.
#   load/run.sh normal 20 60          20 users for 60 seconds
#   STEPS="10:60,50:60" load/run.sh ramp    raise the load in steps
set -eu
name=$1; users=${2:-1}; seconds=${3:-60}
here=$(cd "$(dirname "$0")" && pwd)
out="$here/../reports/load"
mkdir -p "$out"
if [ -n "${STEPS:-}" ]; then size=""; else size="--users $users --spawn-rate 20 --run-time ${seconds}s"; fi
# The load generator may use at most half a CPU, so it does not slow the shop down
docker run --rm --network minikube --cpus 0.5 --user "$(id -u):$(id -g)" \
    -e HOME=/tmp -e STEPS="${STEPS:-}" -v "$here:/load:ro" -v "$out:/out" \
    locustio/locust:2.48.0 -f /load/locustfile.py --headless --only-summary \
    --host "http://$(docker inspect -f '{{.NetworkSettings.Networks.minikube.IPAddress}}' minikube):30090" \
    --csv "/out/$name" --html "/out/$name.html" $size
