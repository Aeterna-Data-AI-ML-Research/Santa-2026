#!/bin/bash
# build the worker image from the master's bundle (as the installer does) and run one short job in it
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; T=$(cat $S/farm/token)
curl -fsSL "http://127.0.0.1:8766/bundle.tgz?t=$T" | nice -n 15 docker build -q -t santa-worker - 2>&1 | tail -4
echo "0193 40" > $S/farm/queue.txt
docker rm -f santa-worker-test >/dev/null 2>&1
docker run -d --name santa-worker-test -e MASTER=http://host.docker.internal:8766 -e NAME=dockertest -e SLOTS=1 -e TOKEN=$T santa-worker >/dev/null
sleep 80; docker logs santa-worker-test 2>&1 | tail -4; docker rm -f santa-worker-test >/dev/null 2>&1
tail -2 $S/farm/farm.log | cut -c1-200
