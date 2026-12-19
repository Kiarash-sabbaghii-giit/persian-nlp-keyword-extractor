# Neural Keyword Extractor

![Demo](demo.gif)

## What it does

Upload a Persian `.txt` or `.pdf` article (or paste text), and this web app automatically extracts the most important keywords using a fine-tuned ParsBERT model. Results include confidence percentages, interactive charts, and saved extraction history for each logged-in user.

## Features

- Persian keyword extraction with ParsBERT
- PDF and TXT file upload
- Confidence threshold and top-N control
- Interactive bar and donut charts
- User registration, login, and per-user history
- SQLite storage
- Environment-based configuration (`.env`)

## Tech Stack

- Django
- PyTorch
- HuggingFace Transformers
- SQLite
- HTML / CSS / JavaScript (Canvas 2D)