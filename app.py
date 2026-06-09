import gradio as gr
import subprocess
import os
import time
import re
import shutil

def update_preview(url):
    if not url or not url.strip():
        return "<i>Paste a YouTube link above</i>"
    match = re.search(r'(?:v=|youtu\.be/)([0-9A-Za-z_-]{11})', url)
    if match:
        vid = match.group(1)
        return f'<iframe width="100%" height="400" src="https://www.youtube.com/embed/{vid}" frameborder="0" allowfullscreen></iframe>'
    return "<b style='color:red'>Invalid YouTube link</b>"

def live_cut(url, start, end, cookies_file, quality):
    if not url or not start or not end:
        return None, "❌ Please fill URL, Start time, and End time"

    filename = f"clip_{int(time.time())}.mp4"
    cookies_path = None

    if cookies_file is not None:
        cookies_path = "/tmp/cookies.txt"
        shutil.copy(cookies_file.name, cookies_path)

    # Quality selection
    if quality == "360p (Fastest)":
        format_str = "bestvideo[height<=360][ext=mp4]+bestaudio[ext=m4a]/best[height<=360][ext=mp4]"
    elif quality == "720p (Better quality)":
        format_str = "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720][ext=mp4]"
    else:
        format_str = "bestvideo[height<=480][ext=mp4]+bestaudio[ext=m4a]/best[height<=480][ext=mp4]"

    cmd = [
        "yt-dlp",
        "--no-check-certificate",
        "--extractor-args", "youtube:player_client=web",
        "--user-agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "-f", format_str,
        "--merge-output-format", "mp4",
        "--no-part",
        "--download-sections", f"*{start.strip()}-{end.strip()}",
        "-o", filename,
        url
    ]

    if cookies_path and os.path.exists(cookies_path):
        cmd.insert(1, "--cookies")
        cmd.insert(2, cookies_path)

    try:
        result = subprocess.run(cmd, timeout=180, capture_output=True, text=True)
        
        if os.path.exists(filename) and os.path.getsize(filename) > 5000:
            return filename, f"✅ Success! Clip ready ({start} - {end})"
        else:
            err = result.stderr[-400:] if result.stderr else "Unknown error"
            return None, f"❌ Failed: {err[:280]}"
    except subprocess.TimeoutExpired:
        return None, "❌ Timeout. Try shorter clip."
    except Exception as e:
        return None, f"❌ Error: {str(e)}"

with gr.Blocks(title="YouTube Clipper") as demo:
    gr.Markdown("# ✂️ YouTube Clipper (Render Version)")
    gr.Markdown("Upload `cookies.txt` below if normal download fails.")

    with gr.Accordion("How to get cookies.txt (recommended)", open=False):
        gr.Markdown("""
        1. Install Chrome extension: **Get cookies.txt LOCALLY**  
        2. Login to YouTube  
        3. Click extension → Export → Save as `cookies.txt`  
        4. Upload it below
        """)

    url = gr.Textbox(label="YouTube URL")
    preview = gr.HTML()

    with gr.Row():
        start = gr.Textbox(label="Start Time (mm:ss)", placeholder="00:01:15")
        end = gr.Textbox(label="End Time (mm:ss)", placeholder="00:02:30")

    quality = gr.Dropdown(
        ["360p (Fastest)", "480p (Balanced)", "720p (Better quality)"],
        value="480p (Balanced)",
        label="Quality"
    )

    cookies = gr.File(label="cookies.txt (optional but helps)", file_types=[".txt"])

    btn = gr.Button("✂️ Cut Clip", variant="primary", size="lg")
    status = gr.Textbox(label="Status", interactive=False)
    output = gr.File(label="Download Your Clip")

    url.change(update_preview, url, preview)
    btn.click(live_cut, inputs=[url, start, end, cookies, quality], outputs=[output, status])

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 7860))
    demo.launch(server_name="0.0.0.0", server_port=port)
