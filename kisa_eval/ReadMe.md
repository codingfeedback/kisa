## 📂 Folder Structure

```
kisa_eval/
├── data/
│   ├── gt/          # Ground Truth (GT) XML files
│   └── output/      # SA (System Alarm) files generated
├── evaluation/
│   ├── utils/       # Helper functions (ROI check, time utils, etc.)
│   ├── parser/      # GT / Map file parsers
│   ├── f1_calculator/  # F1 score evaluation modules
│   ├── sa_writer.py     # Save SA XML files
│   ├── yolo_detector.py # Person detection using YOLO
│   └── main.py          # Main script to generate SA files
```


## 1. Generate SA (System Alarm) Files
Run the main script to detect events and create SA files:
PYTHONPATH=. python evaluation/main.py

## 2. Evaluate F1 Score
After generating SA files, evaluate the F1-score:
PYTHONPATH=. python evaluation/f1_calculator/evaluate.py

