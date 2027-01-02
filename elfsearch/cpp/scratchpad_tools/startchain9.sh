#!/bin/bash
# startchain9.sh : start daychain9.sh detached, once
S=/Volumes/pics/kaggle/santa/work; pgrep -f 'bash [^ ]*daychain9\.sh$' >/dev/null && { echo already running; exit; }
nohup bash $S/daychain9.sh >> $S/night/daychain9.log 2>&1 < /dev/null & 
sleep 1; pgrep -f 'bash [^ ]*daychain9\.sh$'
