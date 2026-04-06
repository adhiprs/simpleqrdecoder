import io
import os
import sys

# Ensure homebrew lib path is discoverable on macOS
if sys.platform == "darwin":
    for p in ["/opt/homebrew/lib", "/usr/local/lib"]:
        if os.path.isdir(p) and p not in os.environ.get("DYLD_LIBRARY_PATH", ""):
            os.environ["DYLD_LIBRARY_PATH"] = p + ":" + os.environ.get("DYLD_LIBRARY_PATH", "")

import requests
from flask import Flask, jsonify, request
from PIL import Image
from pyzbar.pyzbar import decode

app = Flask(__name__)

TIMEOUT = 15  # seconds


@app.route("/")
def index():
    return jsonify({
        "service": "QR Code Decoder API",
        "usage": "/decode?url=<image_url>",
    })


@app.route("/decode")
def decode_qr():
    url = request.args.get("url")
    if not url:
        return jsonify({"error": "Parameter 'url' is required. Usage: /decode?url=<image_url>"}), 400

    try:
        resp = requests.get(url, timeout=TIMEOUT, headers={"User-Agent": "QRDecoder/1.0"})
        resp.raise_for_status()
    except requests.RequestException as e:
        return jsonify({"error": f"Failed to fetch image: {e}"}), 400

    content_type = resp.headers.get("Content-Type", "")
    if "image" not in content_type and not url.lower().endswith((".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp")):
        return jsonify({"error": f"URL does not point to an image (Content-Type: {content_type})"}), 400

    try:
        img = Image.open(io.BytesIO(resp.content))
        decoded = decode(img)
    except Exception as e:
        return jsonify({"error": f"Failed to process image: {e}"}), 500

    if not decoded:
        return jsonify({"success": False, "message": "No QR code found in image"}), 404

    results = []
    for item in decoded:
        results.append({
            "data": item.data.decode("utf-8", errors="replace"),
            "type": item.type,
            "rect": {
                "left": item.rect.left,
                "top": item.rect.top,
                "width": item.rect.width,
                "height": item.rect.height,
            },
        })

    return jsonify({"success": True, "count": len(results), "results": results})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)
