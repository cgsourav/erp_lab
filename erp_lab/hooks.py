app_name = "erp_lab"
app_title = "Erp Lab"
app_publisher = "Unicom"
app_description = "Hands-on ERPNext/Frappe developer lab, assignments, and automated checks."
app_email = "dev@example.com"
app_license = "mit"

# Apps
# ------------------

# Lab scenarios and checkers assume ERPNext APIs and DocTypes exist on the site.
required_apps = ["erpnext"]

add_to_apps_screen = [
	{
		"name": "erp_lab",
		"logo": "/assets/frappe/images/frappe-framework-logo.svg",
		"title": "ERP Lab",
		"route": "/training",
		"has_permission": "erp_lab.utils.check_training_app_permission",
	}
]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/erp_lab/css/erp_lab.css"
# app_include_js = "/assets/erp_lab/js/erp_lab.js"

# include js, css files in header of web template
# web_include_css = "/assets/erp_lab/css/erp_lab.css"
# web_include_js = "/assets/erp_lab/js/erp_lab.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "erp_lab/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
doctype_js = {
	"Lab Submission": "public/js/lab_submission.js",
	"Lab Task": "public/js/lab_task.js",
	"Lab Track": "public/js/lab_curriculum_readonly.js",
	"Lab Scenario": "public/js/lab_curriculum_readonly.js",
}
doctype_list_js = {
	"Lab Task": "public/js/lab_task_list.js",
}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "erp_lab/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "erp_lab.utils.jinja_methods",
# 	"filters": "erp_lab.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "erp_lab.install.before_install"
after_install = "erp_lab.setup.after_install.run_after_install"

# Uninstallation
# ------------

# before_uninstall = "erp_lab.uninstall.before_uninstall"
# after_uninstall = "erp_lab.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "erp_lab.utils.before_app_install"
# after_app_install = "erp_lab.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "erp_lab.utils.before_app_uninstall"
# after_app_uninstall = "erp_lab.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "erp_lab.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }

has_permission = {
	"Lab Track": "erp_lab.permissions.curriculum_has_permission",
	"Lab Scenario": "erp_lab.permissions.curriculum_has_permission",
	"Lab Task": "erp_lab.permissions.curriculum_has_permission",
	"Lab Prerequisite Line": "erp_lab.permissions.curriculum_has_permission",
	"Lab Resource Line": "erp_lab.permissions.curriculum_has_permission",
}

# DocType Class
# ---------------
# Override standard doctype classes

# override_doctype_class = {
# 	"ToDo": "custom_app.overrides.CustomToDo"
# }

# Document Events
# ---------------
# Hook on document methods and events

doc_events = {
	"Lab Submission": {
		"on_update": "erp_lab.submission_notifications.on_lab_submission_update",
	},
	"Lab Track": {"on_update": "erp_lab.search.reindex.on_lab_track_update"},
	"Lab Scenario": {"on_update": "erp_lab.search.reindex.on_lab_scenario_update"},
}

sqlite_search = ["erp_lab.search.lab_sqlite_search.LabSQLiteSearch"]

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"erp_lab.tasks.all"
# 	],
# 	"daily": [
# 		"erp_lab.tasks.daily"
# 	],
# 	"hourly": [
# 		"erp_lab.tasks.hourly"
# 	],
# 	"weekly": [
# 		"erp_lab.tasks.weekly"
# 	],
# 	"monthly": [
# 		"erp_lab.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "erp_lab.install.before_tests"

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "erp_lab.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "erp_lab.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["erp_lab.utils.before_request"]
# after_request = ["erp_lab.utils.after_request"]

# Job Events
# ----------
# before_job = ["erp_lab.utils.before_job"]
# after_job = ["erp_lab.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"erp_lab.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []

# After migrate: role, permissions, workspace, demo content
after_migrate = ["erp_lab.setup.after_install.run_after_migrate"]

# Map friendly URL to www/training_lesson.html (+ .py context)
website_route_rules = [
	{"from_route": "/training/task/<task_code>", "to_route": "training_lesson"},
	{"from_route": "/training/track/<track_code>", "to_route": "training_track"},
]

