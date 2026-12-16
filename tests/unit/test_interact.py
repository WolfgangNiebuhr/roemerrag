"""CLI boundary and TS-08 behavior without external services."""
import sys
from unittest.mock import Mock
import pytest
import requests
import interact as cli


def arguments(monkeypatch, *extra):
    monkeypatch.setattr(sys, 'argv', ['interact.py', '--query', 'Rome?', *extra])


@pytest.mark.parametrize("set_options, expected_set", [
    (["--embedding-set-id", "set"], "set"),
    ([], "local-set"),
])
def test_find_prints_first_ten_chunks(monkeypatch, capsys, set_options, expected_set):
    monkeypatch.setattr(sys, "argv", ["interact.py", "--find", "Rom_100%", *set_options])
    monkeypatch.setattr("interact.EMBEDDING_SET_ID", "local-set")
    monkeypatch.setattr(cli, "VECTOR_API_BASE_URL", "http://vector")
    post = Mock()
    monkeypatch.setattr("interact.post_json", post)
    chunk_ids = [f"chunk-{number}" for number in range(12)]

    def get(url, *, params, timeout):
        assert params["embedding_set_id"] == expected_set
        response = Mock(status_code=200)
        if url == "http://vector/find":
            assert params["query"] == r"%Rom\_100\%%"
            response.json.return_value = {"chunk_ids": chunk_ids}
        else:
            chunk_id = url.rsplit("/", 1)[1]
            assert url == f"http://vector/chunks/{chunk_id}"
            response.json.return_value = {"chunk_id": chunk_id, "chunktext": f"Text {chunk_id}"}
        return response

    http_get = Mock(side_effect=get)
    monkeypatch.setattr("requests.get", http_get)
    assert cli.main() == 0
    assert capsys.readouterr().out == "".join(
        f"{chunk_id}\nText {chunk_id}\n\n" for chunk_id in chunk_ids[:10]
    )
    assert http_get.call_count == 11
    post.assert_not_called()


@pytest.mark.parametrize("options", [["--find", " "], ["--find", "Rom", "--query", "Was ist Rom?"]])
def test_invalid_find_exits_before_http(monkeypatch, options):
    monkeypatch.setattr(sys, "argv", ["interact.py", *options])
    http_get = Mock()
    monkeypatch.setattr("requests.get", http_get)
    with pytest.raises(SystemExit) as caught:
        cli.main()
    assert caught.value.code == 2
    http_get.assert_not_called()


def test_problem_details_are_readable(monkeypatch):
    response = Mock(status_code=503)
    response.json.return_value = {'type':'urn:rag:problem:model-unavailable','title':'Modell fehlt','detail':'Bitte bereitstellen','request_id':'abc'}
    post = Mock(return_value=response)
    monkeypatch.setattr("requests.post", post)
    with pytest.raises(RuntimeError, match='HTTP 503.*Modell fehlt.*Bitte bereitstellen.*abc'):
        cli.post_json('http://example', {}, 'Reranking', 600)
    assert post.call_args.kwargs['timeout'] == (5, 600)


@pytest.mark.parametrize('error,message', [(requests.Timeout(), 'Zeitlimit'), (requests.ConnectionError(), 'nicht erreichbar')])
def test_network_errors_and_exit_code(monkeypatch, capsys, error, message):
    arguments(monkeypatch)
    monkeypatch.setattr("requests.post", Mock(side_effect=error))
    assert cli.main() == 1
    assert message in capsys.readouterr().err


def test_no_context_skips_export(monkeypatch, capsys):
    arguments(monkeypatch)
    monkeypatch.setattr("interact.post_json", Mock(return_value={
        'status': 'no_context', 'response': 'Keine Antwort',
        'retrieved_results': [], 'selected_results': []}))
    export = Mock()
    monkeypatch.setattr(cli, 'export_results', export)
    assert cli.main() == 0
    export.assert_not_called()
    generation_output = capsys.readouterr().out.split("\nAntwortgenerierung\n", 1)[1]
    assert "Modell:" not in generation_output


def test_cli_calls_only_rag_api(monkeypatch):
    monkeypatch.setenv("RAG_API_BASE_URL", "http://rag.example/prefix/")
    arguments(monkeypatch, '--answer-model', 'model', '--top_k', '1')
    response = Mock(status_code=200)
    rows = [{'chunk_id': 'c', 'chunktext': 'text'}]
    response.json.return_value = {'status':'ok', 'response':'answer',
        'retrieved_results':rows, 'selected_results':rows, 'metrics':{}}
    post = Mock(return_value=response)
    monkeypatch.setattr("requests.post", post)
    monkeypatch.setattr(cli, 'export_results', Mock())
    assert cli.main() == 0
    post.assert_called_once()
    assert post.call_args.args == ("http://rag.example/prefix/process",)
    assert post.call_args.kwargs['json']['answer_model'] == 'model'


@pytest.mark.parametrize('extra', [('--metric','bad'),('--num_results','0'),('--top_k','-1')])
def test_invalid_cli_has_exit_two(monkeypatch, extra):
    arguments(monkeypatch, *extra)
    with pytest.raises(SystemExit) as caught:
        cli.main()
    assert caught.value.code == 2


def test_export_failure_aborts(monkeypatch, capsys):
    arguments(monkeypatch)
    rows = [{'chunk_id':'c','chunktext':'text'}]
    monkeypatch.setattr("interact.post_json", Mock(return_value={'status':'ok',
        'response':'answer', 'retrieved_results':rows, 'selected_results':rows}))
    monkeypatch.setattr(cli, 'export_results', Mock(side_effect=OSError('disk full')))
    assert cli.main() == 1
    assert 'disk full' in capsys.readouterr().err


def test_partial_export_write_preserves_previous_results(monkeypatch, capsys, tmp_path):
    arguments(monkeypatch)
    monkeypatch.chdir(tmp_path)
    destination = tmp_path / "search_results.json"
    previous = b'{"query":"Vorher","passages":[["c","alter Text"]]}\r\n'
    destination.write_bytes(previous)
    rows = [{"chunk_id": "c", "chunktext": "neuer Text"}]
    monkeypatch.setattr("interact.post_json", Mock(return_value={
        "status": "ok", "response": "answer", "retrieved_results": rows, "selected_results": rows,
    }))

    def interrupted_dump(data, file, **kwargs):
        file.write('{"query":')
        file.flush()
        raise OSError("disk full")

    monkeypatch.setattr(cli.json, "dump", interrupted_dump)
    assert cli.main() == 1
    output = capsys.readouterr()
    assert "Export fehlgeschlagen: disk full" in output.err
    assert "erfolgreich" not in output.out
    assert destination.read_bytes() == previous
    assert list(tmp_path.iterdir()) == [destination]


def test_non_json_error_does_not_print_raw_body(monkeypatch):
    response = Mock(status_code=502, text='secret html')
    response.json.side_effect = ValueError()
    monkeypatch.setattr("requests.post", Mock(return_value=response))
    with pytest.raises(RuntimeError) as caught:
        cli.post_json('url', {}, 'Retrieval', 60)
    assert 'HTTP 502' in str(caught.value) and 'secret' not in str(caught.value)

@pytest.mark.parametrize('extra,expected', [
    (('--metric','L2'), ('--metric', 'L2', 'cosine', 'euclidean')),
    (('--num_results','101'), ('--num_results', '101', '1 bis 100')),
    (('--top_k','-1'), ('--top_k', '-1', '>= 0')),
    (('--query',' '), ('--query', 'nichtleerer Text')),
    (('--embedding-set-id',' '), ('--embedding-set-id', 'nichtleerer Text')),
    (('--reranker',' '), ('--reranker', 'nichtleerer Text')),
])
def test_invalid_parameter_message_is_specific(monkeypatch, capsys, extra, expected):
    arguments(monkeypatch, *extra)
    post = Mock()
    monkeypatch.setattr("requests.post", post)
    with pytest.raises(SystemExit) as caught:
        cli.main()
    assert caught.value.code == 2
    error = capsys.readouterr().err
    assert all(fragment in error for fragment in expected)
    post.assert_not_called()

@pytest.mark.parametrize('argv,fragments', [
    ([], ('Pflichtparameter fehlen', '--query')),
    (['--query'], ('Parameter --query', 'ein Wert muss angegeben werden')),
    (['--query','q','--metric','L2'], ('Parameter --metric', 'L2', 'erlaubt sind cosine und euclidean')),
    (['--query','q','--metric'], ('Parameter --metric', 'ein Wert muss angegeben werden')),
    (['--query','q','--num_results','abc'], ('Parameter --num_results', 'abc', 'keine ganze Zahl')),
    (['--query','q','--top_k','1.5'], ('Parameter --top_k', '1.5', 'keine ganze Zahl')),
    (['--query','q','--embedding','set'], ('Unbekannte Argumente', '--embedding')),
    (['--query','q','--embedding-set-id'], ('Parameter --embedding-set-id', 'ein Wert muss angegeben werden')),
    (['--query','q','--reranker'], ('Parameter --reranker', 'ein Wert muss angegeben werden')),
    (['--query','q','--unbekannt'], ('Unbekannte Argumente', '--unbekannt')),
])
def test_argparse_errors_are_german(monkeypatch, capsys, argv, fragments):
    monkeypatch.setattr(sys, 'argv', ['interact.py', *argv])
    post = Mock()
    monkeypatch.setattr("requests.post", post)
    with pytest.raises(SystemExit) as caught:
        cli.main()
    assert caught.value.code == 2
    message = capsys.readouterr().err
    assert 'Aufruf:' in message and 'Fehler:' in message
    assert all(fragment in message for fragment in fragments)
    for english in ('invalid choice', 'invalid int value', 'expected one argument', 'required:', 'unrecognized arguments', 'error:'):
        assert english not in message
    post.assert_not_called()


def test_ollama_error_field_is_reported(monkeypatch):
    response = Mock(status_code=500)
    response.json.return_value = {'error': 'CUDA error: shared object initialization failed'}
    monkeypatch.setattr("requests.post", Mock(return_value=response))
    with pytest.raises(RuntimeError, match='Embedding: HTTP 500 - CUDA error: shared object initialization failed'):
        cli.post_json('http://localhost:11434/api/embeddings', {}, 'Embedding', 300)


@pytest.mark.parametrize('body', [{'error': {'secret': 'value'}}, {'error': None}])
def test_nontext_ollama_error_is_not_dumped(monkeypatch, body):
    response = Mock(status_code=500)
    response.json.return_value = body
    monkeypatch.setattr("requests.post", Mock(return_value=response))
    with pytest.raises(RuntimeError) as caught:
        cli.post_json('url', {}, 'Embedding', 300)
    assert str(caught.value) == 'Embedding: HTTP 500'


def test_cli_leaves_answer_default_to_service(monkeypatch):
    arguments(monkeypatch)
    post = Mock(return_value={'status':'no_context', 'response':'empty',
                             'retrieved_results':[], 'selected_results':[]})
    monkeypatch.setattr("interact.post_json", post)
    assert cli.main() == 0
    assert 'answer_model' not in post.call_args.args[1]


def test_output_groups_and_seconds(monkeypatch, capsys):
    arguments(monkeypatch)
    rows = [{'chunk_id':'c', 'chunktext':'text'}]
    monkeypatch.setattr("interact.post_json", Mock(return_value={
        'status':'ok', 'response':'answer', 'retrieved_results':rows, 'selected_results':rows,
        'reranking':{'model':'ranker', 'duration':0.012345},
        'timings':{'embedding_duration':0.4567, 'retrieval_duration':0.1234, 'pipeline_duration':14.5678},
        'metrics':{'generation_duration':12.3456, 'load_duration':0.001,
                   'prompt_eval_duration':None, 'eval_duration':2, 'answer_rate':3.456}}))
    monkeypatch.setattr(cli, 'export_results', Mock())
    assert cli.main() == 0
    output = capsys.readouterr().out
    assert output.index('\nRetrieval\n') < output.index('\nReranking\n') < output.index('\nAntwortgenerierung\n')
    for expected in ('Embedding-Laufzeit: 0.46 s', 'Retrieval-Laufzeit: 0.12 s',
                     'RAG-Pipeline-Gesamtdauer: 14.57 s', 'Laufzeit: 0.01 s', 'Generierungsdauer: 12.35 s', 'Modell-Ladezeit: 0.00 s',
                     'Prompt-Verarbeitung: nicht verfuegbar', 'Antwortgenerierung: 2.00 s',
                     'Antwort-Rate: 3.46 Token/s'):
        assert expected in output
