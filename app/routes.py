
from flask import Blueprint, request, jsonify
from .agent import triage_ticket

api_bp = Blueprint("api", __name__)


@api_bp.route("/triage", methods=["POST"])
def triage():
    """Endpoint to triage a support ticket."""
    data = request.get_json(silent=True) or {}
    description = (data.get("description") or "").strip()

    if not description:
        return jsonify({"error": "description is required"}), 400

    result = triage_ticket(description)
    return jsonify(result), 200


def register_routes(app):
    """Register all blueprints/routes on the Flask app."""
    app.register_blueprint(api_bp)
