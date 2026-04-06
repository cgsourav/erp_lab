# Copyright (c) 2026, Unicom and contributors
# License: MIT. See license.txt

"""Shared constants for seeded lab data and verifiers."""

# Stock module demo — created by setup if possible; verifiers reference this code.
LAB_SANDBOX_ITEM_GROUP = "ERP Lab Sandbox"
LAB_SANDBOX_ITEM_CODE = "LAB-STOCK-DEMO-01"

# Warehouse seeded under the site default company (when one exists) for reproducible stock drills.
LAB_FIXTURE_WAREHOUSE_NAME = "ERP Lab Main Store"

# Expected names for artefact labs (authors must match tasks in after_install).
LAB_EXPECT_CUSTOM_DOCTYPE = "Lab Custom Ticket"
LAB_EXPECT_DESK_PAGE = "erp-lab-build-page"
