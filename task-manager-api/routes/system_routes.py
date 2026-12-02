from flask import Blueprint

from controllers import system_controller

system_bp = Blueprint('system', __name__)

system_bp.get('/')(system_controller.index)
system_bp.get('/health')(system_controller.health)
