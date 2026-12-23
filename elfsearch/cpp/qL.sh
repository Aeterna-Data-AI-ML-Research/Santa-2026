cd /Volumes/pics/kaggle/santa/elfsearch/cpp; while pgrep -f "bed3.py 4 22 2 0117" >/dev/null; do sleep 5; done
python3 /Volumes/pics/kaggle/santa/elfsearch/cpp/bed3.py 4 22 2 0952,0915,0906,0876,0875,0826,0815,0766 vsv@VSA_MS=50 vsb@VSA_AD=1 vsb@VSA_AD=1@VSA_MS=100 > bedL2.log 2>&1
python3 /Volumes/pics/kaggle/santa/elfsearch/cpp/bed3.py 4 22 2 $(cat bed2ids.txt) vsv@VSA_MS=50 vsb@VSA_AD=1 > bedM2.log 2>&1
cat bedL2.log bedM2.log
