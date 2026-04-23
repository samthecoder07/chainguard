# Document Forgery & DeepFake Detection System

## Problem Statement
PS3 - AB PM-JAY Auto-Adjudication Hackathon 2026

## Tech Stack
- Backend: FastAPI, OpenCV, NumPy, Pillow, PyMuPDF, PyPDF, pdfplumber, pytesseract, exifread, imagehash, SciPy, ReportLab
- Frontend: React, Vite, Axios, react-dropzone, Tailwind CSS
- OCR Dependency: Tesseract OCR with Hindi language pack support

## Installation Steps
1. Install Python 3.11 or later.
2. Install Tesseract OCR and the Hindi language pack.
3. Create and activate a virtual environment inside `backend/`.
4. Install backend dependencies:
   `pip install -r backend/requirements.txt`
5. Install frontend dependencies:
   `cd frontend && npm install`

## How To Run
1. Start the backend:
   `cd backend`
   `uvicorn main:app --reload`
2. Start the frontend in another terminal:
   `cd frontend`
   `npm run dev`

## How To Run Batch Processing
1. Ensure the dataset is placed under `dataset/`.
2. Start the backend and call the dataset batch endpoint, or run the batch module directly:
   `cd backend`
   `python -c "from batch.batch_processor import run_batch; run_batch()"`

## API Documentation
- `GET /health`
  Returns API health status.
- `POST /upload`
  Accepts a single PDF, JPG, JPEG, or PNG file and returns the full analysis result JSON.
- `POST /batch`
  Accepts multiple files and returns an array of analysis results.
- `GET /results/{id}`
  Returns a stored JSON result by result identifier.
- `GET /report/{id}`
  Returns the generated forensic PDF report for a result identifier.

## Folder Structure
- `backend/`: FastAPI application, preprocessing, detection stages, scoring, reporting, storage, and batch processing
- `frontend/`: React application for upload, review, and batch analysis workflows
- `dataset/`: Government-provided claim document dataset
- `backend/storage/results/`: Stored JSON results, annotated images, and generated reports
