from flask import Flask, render_template, request, jsonify, send_file
import yt_dlp
import os

app = Flask(__name__)

DOWNLOAD_FOLDER = "downloads"
os.makedirs(DOWNLOAD_FOLDER, exist_ok=True)

progress_data = {"percent": 0}


def progress_hook(d):
    if d['status'] == 'downloading':
        percent = d.get('_percent_str', '0%').replace('%', '')
        try:
            progress_data["percent"] = float(percent)
        except:
            pass


@app.route("/")
def index():
    return render_template("index.html")


# 🎬 Get video info (thumbnail)
@app.route("/info", methods=["POST"])
def info():
    url = request.json.get("url")

    try:
        with yt_dlp.YoutubeDL({'quiet': True}) as ydl:
            info = ydl.extract_info(url, download=False)

        return jsonify({
            "success": True,
            "title": info.get("title"),
            "thumbnail": info.get("thumbnail")
        })

    except Exception as e:
        return jsonify({"success": False, "error": str(e)})


# ⬇️ Download
@app.route("/download", methods=["POST"])
def download():
    url = request.json.get("url")
    quality = request.json.get("quality")
    mode = request.json.get("mode")  # audio or video

    progress_data["percent"] = 0

    if mode == "audio":
        ydl_opts = {
            'format': 'bestaudio/best',
            'outtmpl': f'{DOWNLOAD_FOLDER}/%(title)s.%(ext)s',
            'progress_hooks': [progress_hook],
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }]
        }
    else:
        ydl_opts = {
            'format': quality,
            'outtmpl': f'{DOWNLOAD_FOLDER}/%(title)s.%(ext)s',
            'progress_hooks': [progress_hook]
        }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)

            # Fix for mp3 filename
            if mode == "audio":
                filename = filename.rsplit(".", 1)[0] + ".mp3"

        return jsonify({"success": True, "file": filename})

    except Exception as e:
        return jsonify({"success": False, "error": str(e)})


@app.route("/progress")
def progress():
    return jsonify(progress_data)


@app.route("/get-file")
def get_file():
    path = request.args.get("path")
    return send_file(path, as_attachment=True)


if __name__ == "__main__":
    app.run(debug=True)