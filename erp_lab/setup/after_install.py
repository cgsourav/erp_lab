# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

"""Install / migrate hooks — implementation lives in ``erp_lab.setup.bootstrap``."""

from erp_lab.setup.bootstrap import run_bootstrap


def run_after_install():
	run_bootstrap()


def run_after_migrate():
	run_bootstrap()
