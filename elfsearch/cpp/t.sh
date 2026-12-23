VSA_INC=1 python3 onen.py $1 4 0.3 1 1 &
P=$!; ( sleep 28; pkill -P $P 2>/dev/null ) & wait $P
