cd /Volumes/pics/kaggle/santa/elfsearch/cpp; while pgrep -f "cpp/bed5.sh" >/dev/null; do sleep 3; done
python3 /Volumes/pics/kaggle/santa/elfsearch/cpp/cyc2.py 8 60 2 $(cat bed2ids.txt) vsv@VSA_UP=.3@VSA_CY=1 vsv@VSA_UP=.3@VSA_CY=10 vsv@VSA_UP=.3@VSA_CY=30 vsv@VSA_UP=.1@VSA_PW=0 vsv@VSA_UP=.6@VSA_CY=10 > cyc2.log 2>&1
python3 /Volumes/pics/kaggle/santa/elfsearch/cpp/cross.py 8 14 1 $(cat bed2ids.txt) > cross1.log 2>&1
cat cyc2.log cross1.log
