FROM python:3.11-slim
WORKDIR /app
RUN pip install --no-cache-dir flask certifi requests numpy
COPY rag/*.py /app/rag/
COPY rag_common /app/rag_common
RUN pip install --no-cache-dir -r /app/rag_common/monitoring-requirements.txt
ARG RAG_BUILD_TIME
ENV RAG_BUILD_TIME=${RAG_BUILD_TIME}
EXPOSE 5600
HEALTHCHECK --interval=30s --timeout=5s --retries=3 --start-period=30s \
    CMD ["python", "-c", "import json, sys, urllib.request; sys.exit(json.load(urllib.request.urlopen('http://127.0.0.1:5600/actuator/health', timeout=4))['status'] != 'UP')"]
CMD ["python", "-m", "rag.app"]
