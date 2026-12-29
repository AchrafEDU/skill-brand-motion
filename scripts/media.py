"""ffmpeg من الجهاز، أو من مكتبة imageio-ffmpeg لو غير مثبت"""
import shutil,subprocess
def ffmpeg():
    p=shutil.which('ffmpeg')
    if p: return p
    try: import imageio_ffmpeg;return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception: raise SystemExit('ffmpeg غير موجود. شغّل: python make.py setup')
def run(a,**k): return subprocess.run([ffmpeg(),*a],**k)
