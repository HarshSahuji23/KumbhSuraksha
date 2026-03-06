# simulate_mqtt.ps1
$mosq = "C:\Program Files\Mosquitto\mosquitto_pub.exe"
if (-not (Test-Path $mosq)) {
    Write-Error "mosquitto_pub not found at $mosq. Update path."
    exit 1
}
$rand = New-Object System.Random
while ($true) {
    $pressure = 900 + [math]::Round($rand.NextDouble() * 600)
    $payload = '{"pressure":' + $pressure + '}'
    & $mosq -h localhost -t "kumbh/sensors" -m $payload
    Write-Host "Published -> $payload"
    Start-Sleep -Seconds 2
}
