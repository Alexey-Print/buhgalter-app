[app]

title = Учёт
package.name = uchet2
package.domain = com.aleksey

source.dir = .
source.include_exts = py,png,jpg,jpeg,json
source.exclude_dirs = tests,backups,.git,signing,exports,import
source.exclude_patterns = business_data.json*,run_checks.py

version = 4.44

requirements = python3,kivy==2.3.1,androidstorage4kivy==0.1.1

icon.filename = %(source.dir)s/icon.png

orientation = portrait
fullscreen = 0

android.entrypoint = com.aleksey.uchet.UchetActivity
android.add_src = android_src

android.permissions =
android.archs = arm64-v8a
android.allow_backup = 1
android.api = 33
# 10.12.2026: закреплено — без этого buildozer брал несуществующую build-tools 38.0.0rc1
android.build_tools_version = 35.0.0
android.minapi = 24
android.ndk = 28c
android.accept_sdk_license = True
android.release_artifact = apk

p4a.branch = develop
p4a.commit = 1c9a4b4f817847bd8505d972d1a0e6f965929a88

[buildozer]
log_level = 2
warn_on_root = 1
