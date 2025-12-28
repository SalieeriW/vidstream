#!/bin/bash
set -e

echo "Initializing upload directories..."

mkdir -p /tmp/vidstream/uploads
mkdir -p /tmp/vidstream/videos/processed
mkdir -p /tmp/vidstream/audio

chmod -R 777 /tmp/vidstream

echo "Upload directories created successfully"

