# dashboard/streamlit_app.py
import streamlit as st, requests, io
from PIL import Image

st.set_page_config(page_title='Kumbh Suraksha Dashboard', layout='wide')
st.title('Kumbh Suraksha — Real-Time Crowd Heatmap')

API = st.text_input('Backend API base URL', value='http://localhost:5000')

col1, col2 = st.columns([2,1])
with col1:
    st.header('Live Heatmap')
    if st.button('Refresh'):
        try:
            resp = requests.get(f'{API}/api/heatmap', timeout=5)
            if resp.status_code == 200 and resp.content:
                img = Image.open(io.BytesIO(resp.content))
                st.image(img, use_column_width=True)
            else:
                st.write('No heatmap available yet. Start the pipeline.')
        except Exception as e:
            st.write('Error fetching heatmap:', e)

with col2:
    st.header('Controls')
    if st.button('Start Pipeline'):
        try:
            requests.get(f'{API}/api/start', timeout=3)
        except:
            pass
    if st.button('Stop Pipeline'):
        try:
            requests.get(f'{API}/api/stop', timeout=3)
        except:
            pass
    st.write('Status:')
    try:
        status = requests.get(f'{API}/api/status', timeout=3).json()
        st.json(status)
        if status.get('last_minute_count') is not None:
             st.metric("Total People (Previous 1 Min)", status.get("last_minute_count", 0))
             st.metric("Current Min Tracking", status.get("current_minute_count", 0))
    except Exception:
        st.write('Cannot reach backend')
