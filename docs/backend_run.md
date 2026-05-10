# PulseX Backend Run

Use the FastAPI backend for local API routes:

```bash
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

Expected verification endpoints:

- `http://127.0.0.1:8000/`
- `http://127.0.0.1:8000/api/pulsex/latest`

Common mistake:

- Do **NOT** use `python -m http.server` for backend API work. That only serves static files and will return `File not found` for `/api/pulsex/latest`.

