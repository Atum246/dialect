"""
Dialect Library Modules — Extended functionality for Dialect 📚
"""

from .web import register_web
from .database import register_db
from .extended import register_extended


def register_all_libs(env):
    """Register all library modules into the environment."""
    register_extended(env)
    register_db(env)
    register_web(env)
