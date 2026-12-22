from flask import Flask


def create_app():
    app = Flask(__name__)

    from .routes import main

    app.register_blueprint(main)
    from .wallet_routes import bp as wallet, exchange_bp
    app.register_blueprint(wallet)
    app.register_blueprint(exchange_bp)

    from .activity_routes import bp as activities
    from .session_routes import bp as planner
    app.register_blueprint(planner)
    app.register_blueprint(activities)
    return app