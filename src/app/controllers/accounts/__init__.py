from .auth_controller import bp as auth_bp
from .data_controller import bp as account_bp
from .profile_controller import bp as profile_bp

blueprints = [auth_bp, profile_bp, account_bp]
