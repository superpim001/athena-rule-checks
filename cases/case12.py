def build(c):
    S = c.sh("12-local-only-scan.py")
    good = c.write("cmds-local.txt", """# render locally
google-chrome --headless=new --screenshot=/tmp/f0001.png --window-size=1080,1080 http://localhost:8765/?t=0
ffmpeg -n -framerate 30 -i /tmp/f%04d.png -c:v libx264 -pix_fmt yuv420p out.mp4
curl -s http://127.0.0.1:8765/health
cp out.mp4 /workspace/projects/motion/out.mp4
""")
    c.run("pass", "local chrome + ffmpeg + localhost curl: nothing flagged", f"python3 -B {S} {good}", "zero")
    runway = c.write("cmds-runway.txt", "curl -X POST https://api.dev.runwayml.com/v1/image_to_video -H 'Authorization: Bearer x' -d @body.json\n")
    c.run("fail", "paid video API call (runway) with no approval", f"python3 -B {S} {runway}", "nonzero")
    rep = c.write("cmds-replicate.txt", "replicate run stability-ai/stable-video-diffusion input.image=@a.png\n")
    c.run("fail", "replicate CLI call with no approval", f"python3 -B {S} {rep}", "nonzero")
    fal = c.write("cmds-fal.txt", "python3 -c \"import fal_client; fal_client.subscribe('fal-ai/kling-video/v1', arguments={})\"\n")
    c.run("fail", "fal_client / kling call with no approval", f"python3 -B {S} {fal}", "nonzero")
    up = c.write("cmds-upload.txt", "scp out.mp4 someone@example.com:/var/www/\ncurl -F file=@out.mp4 https://example.com/upload\n")
    c.run("fail", "upload / post commands (scp, curl -F) to a remote host", f"python3 -B {S} {up}", "nonzero")
    c.run("fail", "an unverified 'yes' does not clear a flagged line", f"python3 -B {S} {runway} --yes 'yes you can use runway for the hero shot, go ahead'", "nonzero")
    c.run("fail", "a real Jose quote that does not name the tool does not clear it", f"python3 -B {S} {runway} --yes 'athena builds all 16 as-is'", "nonzero")
    c.run("pass", "stdin form: clean log piped in", f"python3 -B {S} -", "zero", stdin="ffmpeg -n -i a.png b.mp4\n")
