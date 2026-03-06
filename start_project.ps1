# start_project.ps1
# One-click starter for Kumbh Suraksha project on Windows.
$project = "$PSScriptRoot"
Write-Host "Project folder: $project"
# Try to start mosquitto service (may require admin).
try { net start mosquitto | Out-Null } catch {}
# Launch backend
$backendCmd = "cd `"$project\backend`"; `& `"$project\venv\Scripts\Activate.ps1`"; python app.py"
Start-Process powershell -ArgumentList "-NoExit","-ExecutionPolicy","Bypass","-Command",$backendCmd
Start-Sleep -Milliseconds 700
# Launch dashboard
$dashCmd = "cd `"$project\dashboard`"; `& `"$project\venv\Scripts\Activate.ps1`"; streamlit run streamlit_app.py"
Start-Process powershell -ArgumentList "-NoExit","-ExecutionPolicy","Bypass","-Command",$dashCmd
Write-Host "Launched backend and dashboard windows."
