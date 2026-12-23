cd /Volumes/pics/kaggle/santa/elfsearch/cpp; while pgrep -f "bed3.py 7 22 2" >/dev/null; do sleep 2; done
python3 bed3.py 8 22 2 $(cat bed2ids.txt) vsk@VSA_CL=0 vsk@VSA_CL=20@VSA_CDM=5 vsk@VSA_CL=50@VSA_CDM=5 > bed5.log 2>&1
ROUGH=1 python3 bed3.py 8 22 2 $(cat bed3ids.txt) vsk@VSA_CL=0 vsk@VSA_CL=20@VSA_CDM=5 vsk@VSA_CL=50@VSA_CDM=5 vsk@VSA_CL=0@VSA_MS=0 > bed6.log 2>&1
cat bed5.log bed6.log
