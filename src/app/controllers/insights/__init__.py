from .dashboard_controller import bp as dashboard_bp
from .records_controller import bp as records_bp
from .report_controller import bp as report_bp

blueprints = [dashboard_bp, report_bp, records_bp]
