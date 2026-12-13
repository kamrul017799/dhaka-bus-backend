"""
run.py - the entry point: the file that starts the app.

WHY THIS FILE EXISTS
    Something has to call create_app(). The "flask" command looks for it
    through FLASK_APP=run.py in .flaskenv, and production servers (Gunicorn,
    Day 9) are started with "gunicorn run:app".

WHAT IF WE DON'T USE IT
    The flask command would not know which app to run.
"""
from app import create_app

app = create_app()

if __name__ == "__main__":
    # Lets you also start the app with: python run.py
    app.run(debug=True)