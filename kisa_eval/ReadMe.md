# WIS 2025 Demo Project

This project was created for the **2025 World IT Show (WIS)**.

- **Created on:** April 20, 2025  
- **Deadline:** April 23, 2025

## 📦 Environment Requirements

To run this project properly, please use the following environment setup:

- **Python version:** 3.10 or lower  
  (Due to compatibility with `PySide2`)
- **Required packages:**
  - PySide2
  - ultralytics

You can create a virtual environment and install the dependencies with:

```bash
# Create a virtual environment with Python 3.10
pyenv install 3.10.13
pyenv virtualenv 3.10.13 wis_aicam310
pyenv activate wis_aicam310

# Install dependencies
pip install PySide2==5.15.2.1 ultralytics

# Using conda
conda create -n wis_aicam310 python=3.10
conda activate wis_aicam310
conda install -c conda-forge pyside2
```

## Inference/Demo 

```bash
# rtsp camera 
python scripts/inference_with_botsort.py --camera

# rtsp camera & apple silicon
python scripts/inference_with_botsort.py --camera --device mps
```