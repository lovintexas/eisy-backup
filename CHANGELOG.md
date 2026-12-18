## v1.4.0 - 2026-12-18

- Added reporting of files and directories skipped by the native eisy backup routine.
- Backup history displays affected plugin names, slot numbers and skipped paths.
- Added live backup completion warnings to the web interface.
- Added IoX backup warning status and result values.
- Added Affected Plugins and Skipped Files/Directories drivers.
- Older backups without skipped-file metadata are identified as unknown.
- Backups completed with warnings remain available for download and external backup copies.

# Changelog

## 1.3.2 — HTTPS Redirect and Login Improvements

- Added automatic HTTP-to-HTTPS redirects on port 8768.
- Added Enter-key submission for the login form.
- Preserved HTTPS authentication using a local Uvicorn backend.


## 1.2.0 — USB Backup Support

- Added USB Backup Storage listing and direct ZIP downloads in the web interface.
- Added safe USB unmount and unregister operations.
- Added restricted privileged helper for USB mount management.
- Added automatic mounting of the registered USB drive at system startup.
- Added documentation for USB registration and reinstall requirements.

- Added automatic USB backup copying after successful native eisy backups.
- Added USB device selection, enable/disable control, and independent USB retention settings.
- Added ZIP integrity verification before and after copying to USB storage.
- Added temporary-file handling for interrupted USB copies.
- Added USB Backup child node in IoX with mount, write-access, and free-space status.
- Added Check USB command and periodic USB status polling.
- Added Last USB Backup Result status with Success, Failed, Disabled, and Never Run states.
- Persisted USB backup results in backup history and restored them after plugin restart.
- Kept USB copy failures independent of the primary backup success status.

## 1.1.1 — Backup History Permissions Fix

- Fixed HTTP 500 errors when creating native eisy-ui backups.
- Granted the eisyui service read/write access to backup history.
- Preserved FreeBSD ACL permissions when replacing backup_history.json.
- Maintained restricted access to backup history files.

## 1.1.0 — NAS REST Backup Access

- Added REST endpoint `/api/backup/latest` to download the newest successful backup available locally.
- Added dedicated bearer-token authentication for automated NAS downloads.
- Added NAS Backup Access section to the HTML interface.
- Added Show Token, Copy Token, and Regenerate Token controls.
- Added secure persistent API token storage.
- Added NAS setup instructions to README and Plugin Guide.
- Preserved existing browser authentication and backup functionality.

## 1.0.0 — Initial Release

- On-demand native eisy backups.
- Google Drive integration.
- Backup history and local downloads.
- Google Drive folder configuration.
- Backup retention management.
- IoX backup status reporting.
