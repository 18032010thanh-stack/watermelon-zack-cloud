#!/usr/bin/env bash
set -euo pipefail
mkdir -p source/inventory source/locations
fetch() { gh api "repos/${GITHUB_REPOSITORY}/actions/artifacts/$1/zip" > "$2"; echo "$3  $2" | sha256sum -c -; }
fetch 15990956814 source/baseline.zip f81d603423f837009b5f45b395bdcd8217bff8c8e028c12425fa3b824858b448
unzip -j source/baseline.zip Modern_City_Original.blend -d source
sha256sum source/Modern_City_Original.blend > source/source.sha256
fetch 15991399953 source/inventory.zip d9e6eb2c17bf1fb616f38e4c86def0f359c8f2b64501274260424e37c0478718
unzip -q source/inventory.zip -d source/inventory
fetch 15992672262 source/locations.zip 749cf54b4df2d089ffccb7dcd704fd80e403db51883751beeaae3f00131a216b
unzip -q source/locations.zip -d source/locations
sudo apt-get update -qq
sudo apt-get install -y blender libegl1 libgl1 libgl1-mesa-dri xvfb xauth python3-numpy python3-pil fonts-dejavu-core ffmpeg time
python3 -m py_compile bo-modern-city-consolidated/*.py
blender -b --factory-startup --python-exit-code 1 --python-expr 'import bpy,numpy; print(bpy.app.version_string)'
