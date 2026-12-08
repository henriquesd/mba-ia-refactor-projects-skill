from flask import jsonify

from models import report
from models.user import User


def summary_report():
    return jsonify(report.summary()), 200


def user_report(user_id):
    return jsonify(report.user_report(User.get_or_404(user_id))), 200
