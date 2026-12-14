from app import create_app
import os

app = create_app()

if __name__ == "__main__":
    # Debug must never default to on. Enable explicitly for local dev only.
    debug = (os.getenv('FLASK_DEBUG') or '').lower() == 'true'
    host = os.getenv('FLASK_HOST') or '127.0.0.1'
    port = int(os.getenv('FLASK_PORT') or '5000')
    app.run(debug=debug, host=host, port=port)
