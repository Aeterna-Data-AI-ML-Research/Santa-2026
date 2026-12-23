cd /Volumes/pics/kaggle/santa/elfsearch/cpp; while pgrep -f "elfsearch/cpp/q2.sh" >/dev/null; do sleep 3; done
python3 /Volumes/pics/kaggle/santa/elfsearch/cpp/bed3.py 8 22 2 $(cat bed3ids.txt) vsv@VSA_MS=50 vsv@VSA_TS=0@VSA_BIG=80 vsv@VSA_TS=0@VSA_BIG=80@VSA_MR=3 > bed7.log 2>&1
cat bed7.log
