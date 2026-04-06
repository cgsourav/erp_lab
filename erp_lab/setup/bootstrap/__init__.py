# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

"""Post-install and post-migrate bootstrap for erp_lab.

Phases are **idempotent**: repeated runs create missing records, backfill fields, and
patch workspace content without duplicating core curriculum rows. Operators should still
expect workspace **layout** updates from code on migrate (see docs/OPERATOR.md).
"""

from __future__ import annotations

from erp_lab.setup.bootstrap.curriculum_seed import run_curriculum_seed_phase
from erp_lab.setup.bootstrap.roles_permissions import run_roles_permissions_phase
from erp_lab.setup.bootstrap.settings_fixtures import run_settings_fixtures_phase
from erp_lab.setup.bootstrap.workspace_ops import ensure_workspace_created, patch_workspace_layout


def run_bootstrap() -> None:
	run_roles_permissions_phase()
	run_settings_fixtures_phase()
	ensure_workspace_created()
	run_curriculum_seed_phase()
	patch_workspace_layout()
