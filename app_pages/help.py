import streamlit as st


st.title("Help and privacy")

st.subheader("Where your footage goes")
st.write(
    "Uploaded footage is processed locally. Temporary uploads, event clips, the database "
    "and diagnostic logs stay in the local data directory and are ignored by Git."
)

st.subheader("What detection can and cannot do")
st.write(
    "The system detects movement and applies simple shape rules for broad categories. "
    "It does not identify people or prove an intrusion. Lighting, camera shake, distance "
    "and camera angle can cause missed events or false alarms."
)

st.subheader("Supported formats")
st.write(
    "MP4, AVI, MOV, MKV and WebM, up to 2 GB per upload. Some codecs may not decode. "
    "FFmpeg is used when available to convert saved clips to browser-friendly H.264."
)
st.caption("Run the app with `python -m streamlit run app.py`.")
