import json
from pathlib import Path
from tempfile import TemporaryDirectory

from .gold import require, timestamp


def publish(client, experiment, params, metrics, configuration, *, run_name=None, start_time=None):
    attempt = timestamp()
    print(f"evaluate_attempt_id={attempt}", flush=True)
    run_id = None
    try:
        run_id = client.create_run(experiment, start_time=start_time,
                                   tags={"evaluate_attempt_id": attempt}, run_name=run_name).info.run_id
        expected_params = {key: str(value) for key, value in params.items()}
        expected_params.update({key + "_status": "nicht bewertbar" for key, value in metrics.items() if value is None})
        expected_metrics = {key: value for key, value in metrics.items() if value is not None}
        for key, value in expected_params.items():
            client.log_param(run_id, key, value, synchronous=True)
        for key, value in expected_metrics.items():
            client.log_metric(run_id, key, value, synchronous=True)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "configuration.json"
            payload = json.dumps(configuration, ensure_ascii=False, indent=2).encode("utf-8")
            path.write_bytes(payload)
            client.log_artifact(run_id, str(path))
            saved = client.get_run(run_id)
            if start_time is not None:
                require(saved.info.start_time == start_time, "MLflow start_time")
            require(saved.data.params == expected_params, "MLflow parameters")
            require(saved.data.metrics == expected_metrics, "MLflow metrics")
            download = Path(directory) / "download"
            download.mkdir()
            restored = client.download_artifacts(run_id, path.name, str(download))
            require(Path(restored).read_bytes() == payload, "MLflow configuration.json")
        try:
            client.set_terminated(run_id, status="FINISHED")
        except Exception as exc:
            try:
                status = client.get_run(run_id).info.status
            except Exception:
                raise RuntimeError("MLflow-Abschluss unbestätigt") from exc
            if status != "FINISHED":
                raise
    except Exception as exc:
        raise RuntimeError(f"MLflow: run_id={run_id}, evaluate_attempt_id={attempt}: {exc}") from exc
    return run_id
