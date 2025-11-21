from flask import Flask
from .routes import register_routes
from dotenv import load_dotenv
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

load_dotenv()


def create_app() -> Flask:
    """Application factory to create and configure the Flask app."""
    app = Flask(__name__)

    # Register blueprints / routes
    register_routes(app)

    # global rate limiter: 60 requests per minute per client IP
    limiter = Limiter(
        key_func=get_remote_address,
        default_limits=["60 per minute"],
        storage_uri="memory://",
    )
    limiter.init_app(app)

    return app
