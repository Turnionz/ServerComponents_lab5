import os

from flask import Flask

from app import models  # noqa: F401
from app.extensions import db, migrate
from app.rpc.routes import rpc_bp
from app.views.account import account_bp
from app.views.category import category_bp
from app.views.record import record_bp


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
        "DATABASE_URL",
        "sqlite:///expense.db",
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(app)
    migrate.init_app(app, db)

    app.register_blueprint(category_bp)
    app.register_blueprint(account_bp)
    app.register_blueprint(record_bp)
    app.register_blueprint(rpc_bp)

    return app
