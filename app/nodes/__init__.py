"""
Node functions for the financial analysis agent.
"""

from .supervisor import run as supervisor, route as supervisor_route
from .fundamentals_worker import run as fundamentals_run
from .technicals_worker import run as technicals_run
from .news_worker import run as news_run
from .macro_worker import run as macro_run
from .validate import run as validate_run