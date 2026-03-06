
Kumbh Suraksha - Corrected Project Bundle
----------------------------------------
How to run (Windows PowerShell):

1. Open PowerShell and go to project folder:
   cd "C:\Users\<you>\OneDrive\Desktop\Kumbh_Suraksha_Corrected_Project"

2. Create virtualenv (if not created):
   python -m venv venv
   venv\Scripts\activate

3. Install dependencies:
   pip install -r requirements.txt

4. Start Mosquitto (if installed as service):
   Start-Process powershell -Verb runAs -ArgumentList 'net start mosquitto'

5. Run the one-click starter (or run backend and dashboard manually):
   Right-click start_project.ps1 -> Run with PowerShell
   or in PowerShell: powershell -ExecutionPolicy Bypass -File .\start_project.ps1

Files included:
- backend/: Flask server and modules
- dashboard/: Streamlit app
- frontend/: simple React app (optional)
- start_project.ps1 : opens backend + dashboard windows
- simulate_mqtt.ps1 : publishes MQTT sensor messages every 2s (update mosquitto path if needed)
