import os
import secrets

from dotenv import load_dotenv
from flask import Flask

from src.web.routes import obter_csrf_token, web_bp
from src.web.session_store import UserSessionStore


def create_app(session_store=None, testing=False):
    """Cria e configura a aplicação web Flask do SIGAA Flow."""
    load_dotenv()

    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY") or secrets.token_hex(32)
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["TESTING"] = bool(testing)

    app.extensions["session_store"] = session_store or UserSessionStore()
    app.register_blueprint(web_bp)

    @app.context_processor
    def inject_csrf_token():
        return {"csrf_token": obter_csrf_token}

    return app


app = create_app()


if __name__ == "__main__":
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "").lower() in {"1", "true", "yes"}
    app.run(host=host, port=port, debug=debug)
