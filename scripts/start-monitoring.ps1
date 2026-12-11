$ErrorActionPreference = 'Stop'

function Invoke-Podman {
    & podman @args
    if ($LASTEXITCODE -ne 0) { throw "podman $($args[0]) fehlgeschlagen ($LASTEXITCODE)." }
}

$config = Join-Path (Split-Path $PSScriptRoot -Parent) 'monitoring'
Invoke-Podman network create --ignore rag-monitoring
Invoke-Podman volume create --ignore tempo-data
Invoke-Podman volume create --ignore grafana-data

& podman pod exists monitoring-pod
if ($LASTEXITCODE -eq 1) {
    $podOptions = @('--name', 'monitoring-pod', '--network', 'rag-monitoring',
        '--network-alias', 'rag-tempo', '-p', '127.0.0.1:3000:3000')
    Invoke-Podman pod create @podOptions
} elseif ($LASTEXITCODE -ne 0) {
    throw 'Podman konnte den Monitoring-Pod nicht prüfen.'
}

& podman container exists rag-tempo
if ($LASTEXITCODE -eq 1) {
    $tempoImage = 'localhost/rag-tempo:2.9.0-healthcheck'
    Invoke-Podman build --format docker -t $tempoImage -f (Join-Path $config 'Dockerfile.tempo') $config
    $tempoOptions = @('--pod', 'monitoring-pod', '--name', 'rag-tempo',
        '-v', 'tempo-data:/var/tempo:U', '-v', "${config}/tempo.yaml:/etc/tempo.yaml:ro")
    Invoke-Podman create @tempoOptions $tempoImage '-config.file=/etc/tempo.yaml'
} elseif ($LASTEXITCODE -ne 0) {
    throw 'Podman konnte den Tempo-Container nicht prüfen.'
}

& podman container exists rag-grafana
if ($LASTEXITCODE -eq 1) {
    $grafanaOptions = @('--pod', 'monitoring-pod', '--name', 'rag-grafana',
        '--health-cmd', 'curl -fsS --max-time 4 http://127.0.0.1:3000/api/health',
        '--health-interval', '30s', '--health-timeout', '5s', '--health-retries', '3', '--health-start-period', '30s',
        '-v', 'grafana-data:/var/lib/grafana:U',
        '-v', "${config}/provisioning:/etc/grafana/provisioning:ro",
        '-v', "${config}/dashboards:/var/lib/rag-dashboards:ro")
    Invoke-Podman create @grafanaOptions docker.io/grafana/grafana:12.4.0
} elseif ($LASTEXITCODE -ne 0) {
    throw 'Podman konnte den Grafana-Container nicht prüfen.'
}

Invoke-Podman pod start monitoring-pod
