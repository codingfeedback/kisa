#!/bin/bash

conda activate kisa
pyinstaller --onefile --add-data "weights/*.pt:weights" main.py
