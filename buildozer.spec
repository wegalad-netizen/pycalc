[app]

title = PyCalc
package.name = pycalc
package.domain = org.pycalc

source.dir = .
source.include_exts = py,png,jpg,kv,atlas
source.exclude_dirs = tests, ci, bin, apk, artifacts, .buildozer, .git, .github
source.exclude_patterns = README.md, requirements.txt, screenshot*.png

version = 1.0.0

# Kivy-only; everything else is in the Python standard library.
# Pin charset-normalizer: 3.5.x publishes Android-only wheels that p4a's
# pure-Python install step cannot install. 3.4.4 uses a universal wheel.
requirements = python3,kivy==2.3.1,charset-normalizer==3.4.4

icon.filename = %(source.dir)s/icon.png
icon.adaptive_foreground.filename = %(source.dir)s/icon-fg.png
icon.adaptive_background.filename = %(source.dir)s/icon-bg.png

orientation = portrait
fullscreen = 1

# The target phone is arm64. Add armeabi-v7a here if you need 32-bit devices.
android.archs = arm64-v8a
android.accept_sdk_license = True
android.enable_androidx = True
android.allow_backup = True

# Keep the APK reasonably small; tests/screenshots are not shipped.
android.no_compile_pyo = False

[buildozer]

log_level = 2
warn_on_root = 1
