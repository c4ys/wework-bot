"""
Piccolo app registration.
"""
import os

APP_NAME = "app"

# Register table modules for migrations and schema generation
APP_CONFIG = {
    "table_classes": [
        "app.tables.knowledge.KnowledgeEntry",
        "app.tables.session.Session",
        "app.tables.session.Message",
        "app.tables.mcp.McpServer",
        "app.tables.admin.AdminUser",
    ],
}

# Directory containing this app
APP_MODULE_PATH = os.path.dirname(os.path.abspath(__file__))
