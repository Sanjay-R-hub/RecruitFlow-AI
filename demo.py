"""RecruitFlow AI public portfolio demo: disposable, fictional-data workspaces.
Each new URL gets a random workspace ID. Browser refresh keeps that workspace.
Sharing the URL shares access to its fictional demo data. No real data allowed.
"""
import re
import uuid
import tempfile
from pathlib import Path
import streamlit as st
import db

workspace = st.query_params.get('workspace', '')
if not re.fullmatch(r'[a-f0-9]{32}', str(workspace)):
    workspace = uuid.uuid4().hex
    st.query_params['workspace'] = workspace

folder = Path(tempfile.gettempdir()) / 'recruitflow_public_demo'
folder.mkdir(parents=True, exist_ok=True)
db.DB_PATH = folder / (workspace + '.db')

import runpy
runpy.run_path(str(Path(__file__).resolve().parent / 'app.py'), run_name='__main__')
st.warning('Public portfolio demo: fictional data only. The URL identifies a disposable workspace, not a private account.')
