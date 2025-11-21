from app import create_app

app = create_app()  # this is what Gunicorn/Docker will use as 'app.main:app'

if __name__ == "__main__":
    # Local development only
    app.run(host="0.0.0.0", port=8000, debug=True)
