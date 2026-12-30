# SARTHI AI Platform Overview & FAQ

## What is SARTHI AI?
SARTHI AI (Smart AI Road Damage Intelligence & Community Reporting Platform) connects citizens and municipal road engineering authorities using computer vision, geospatial mapping, and data analytics.

## How does AI detection work?
Uploaded road images are validated with OpenCV and processed by an Ultralytics YOLO object detection model trained on the Road Damage Dataset (RDD2022) taxonomy: D00 (Longitudinal Crack), D10 (Transverse Crack), D20 (Alligator Crack), and D40 (Pothole). If custom road-damage weights are not yet trained locally, the system explicitly indicates fallback/pretrained model status and never fabricates fake confidence scores.

## Can citizens access municipal admin tools?
No. Role-based JWT authentication enforces strict separation: citizens can run AI detection, submit reports, track their reports, view the public map, and use the chatbot; only authenticated municipal authority accounts can update report statuses, write official municipal review notes, trigger ETL/PySpark batch analytics, and manage all citywide reports.

## How are PDF reports generated?
Every report includes a downloadable ReportLab PDF dossier containing the report ID, category, severity, coordinates, AI confidence metadata, original & annotated images, status timeline, and municipal review notes.

