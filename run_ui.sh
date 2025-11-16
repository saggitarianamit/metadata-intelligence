#!/bin/bash
# Launch script for Metadata Intelligence System UI

cd /home/amityada/metadata-intelligence
source venv/bin/activate
streamlit run src/ui/app.py --server.port 8501 --server.address localhost
