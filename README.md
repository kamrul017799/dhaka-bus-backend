# Dhaka Bus Route Finder - Backend (Flask REST API)

Finds buses, transfers and fares between stops in Dhaka.
The frontend (React) lives in a separate repository.

## Run it locally (Windows)

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env      # then fill in your own values
flask run
```

- API: http://127.0.0.1:5000/api/health
- Swagger docs: http://127.0.0.1:5000/docs
