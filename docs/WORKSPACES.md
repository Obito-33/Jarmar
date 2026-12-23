# MODX Local Coding Workspace

The v0.2 workspace can register an existing absolute folder, browse files, open UTF-8 text files up to 1 MB, and save edits inside that folder. Hidden folders and common dependency/build folders are omitted from the explorer.

Every file path is resolved and checked against the registered project root. Traversal and symlink escapes are rejected. Save operations require an existing parent directory. No terminal command execution is available in this milestone.

API:
- GET /api/workspaces
- POST /api/workspaces with { "name": "Project", "path": "absolute folder path" }
- GET /api/workspaces/{id}/files?path=relative/folder
- GET /api/workspaces/{id}/file?path=relative/file.py
- PUT /api/workspaces/{id}/file?path=relative/file.py with { "content": "..." }

Keep the backend on 127.0.0.1. Do not register folders containing secrets or unrelated personal files. Review AI-generated code before saving.
