"""Controlled HTTP dependencies for the monitoring regression test."""

import threading
import time

from flask import Flask, jsonify, request

from rag_common.monitoring import install_monitoring


vector = Flask("monitoring-test-vector")
install_monitoring(vector, "vector-api")


@vector.post("/search")
def search():
    if request.json["embedding_set_id"] == "slow":
        time.sleep(1.5)
        return jsonify(results=[])
    return "MONITORING_TEST_PRIVATE_PROVIDER_BODY"


ollama = Flask("monitoring-test-ollama")


@ollama.post("/api/embed")
def embed():
    return jsonify(embeddings=[[1.0] + [0.0] * 1023])


for upstream, port in ((vector, 5500), (ollama, 11434)):
    threading.Thread(
        target=upstream.run, kwargs={"host": "127.0.0.1", "port": port}, daemon=True,
    ).start()

from rag.app import app

app.run(host="0.0.0.0", port=5600)
