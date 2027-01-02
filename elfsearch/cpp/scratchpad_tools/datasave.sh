#!/bin/bash
# datasave.sh END_EPOCH : every 20 minutes commit the working data (best programs, queue, logs, tables) to the data history in santa/work/.git.
# Added 2 Jan after the old working folder outside the project was deleted. This history has no remote: it must never be pushed to the public repository.
S=/Volumes/pics/kaggle/santa/work
while [ "$(date +%s)" -lt "$1" ]; do
  if cd "$S" 2>/dev/null && [ -d .git ]; then git add -A 2>/dev/null; git diff --cached --quiet || git -c user.name=Moran -c user.email=work@localhost commit -q -m "data $(date '+%d %b %H:%M')" >> "$S/night/datasave.log" 2>&1; fi
  sleep 1200
done
