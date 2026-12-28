# Santa farm worker: our annealer (vslow.cpp) built for this machine's own processor, plus the small pull loop. No project data inside.
ARG BASE=mirror.gcr.io/library/python:3.13-slim
FROM ${BASE}
RUN apt-get update && apt-get install -y --no-install-recommends g++ && rm -rf /var/lib/apt/lists/*
WORKDIR /opt/santa
COPY vslow.cpp worker.py /opt/santa/
RUN for w in 3 4 5 6 7; do g++ -O3 -march=native -std=c++20 -w -DWW=$w vslow.cpp -o vslow$w || g++ -O3 -std=c++20 -w -DWW=$w vslow.cpp -o vslow$w || exit 1; done
ENV PYTHONUNBUFFERED=1
CMD ["python","worker.py"]
