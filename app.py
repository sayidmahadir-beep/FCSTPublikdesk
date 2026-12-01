import streamlit as st
from modules.dashboard import render

st.set_page_config(
    page_title="Meteorologi Publik - BMKG Gorontalo",
    page_icon="🌤️",
    layout="wide"
)

render()