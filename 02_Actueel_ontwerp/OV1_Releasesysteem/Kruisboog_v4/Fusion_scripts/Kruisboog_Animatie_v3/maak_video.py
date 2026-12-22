# -*- coding: utf-8 -*-
"""
Maakt een mp4 van de beelden die het animatiescript in Fusion schreef (SAVE_FRAMES = True).
Run dit BUITEN Fusion, in de Terminal:
    cd <deze map>
    python3 maak_video.py
Resultaat in deze map:
    <mapnaam>.mp4                 de video
    <mapnaam>_ondertitels.mp4     dezelfde video met de fases als ondertitels (als dat lukt)
Nodig: ffmpeg (brew install ffmpeg) OF het Python-pakket imageio-ffmpeg (wordt zelf geinstalleerd).
"""
import os, sys, shutil, subprocess

here = os.path.dirname(os.path.abspath(__file__))
frames = os.path.join(here, 'video_frames')
name = os.path.basename(here)
if not os.path.isfile(os.path.join(frames, 'f0000.png')):
    sys.exit('Geen beelden gevonden in %s.\nZet SAVE_FRAMES = True in het animatiescript en run het eerst in Fusion.' % frames)
fps = '30'
try: fps = open(os.path.join(frames, 'fps.txt')).read().strip() or '30'
except Exception: pass

ff = shutil.which('ffmpeg')
if not ff:
    try:
        import imageio_ffmpeg
    except ImportError:
        print('ffmpeg niet gevonden: ik installeer imageio-ffmpeg ...')
        subprocess.run([sys.executable, '-m', 'pip', 'install', '--user', 'imageio-ffmpeg'], check=False)
        import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()

out = os.path.join(here, name + '.mp4')
cmd = [ff, '-y', '-framerate', fps, '-i', os.path.join(frames, 'f%04d.png'),
       '-vf', 'scale=trunc(iw/2)*2:trunc(ih/2)*2', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', out]
print(' '.join(cmd)); r = subprocess.run(cmd)
if r.returncode != 0: sys.exit('ffmpeg gaf een fout.')
print('Video:', out)

srt = os.path.join(frames, 'ondertitels.srt')
if os.path.isfile(srt):
    out2 = os.path.join(here, name + '_ondertitels.mp4')
    # 1) ondertitels in het beeld branden (lukt als ffmpeg libass heeft)
    r = subprocess.run([ff, '-y', '-i', out, '-vf', "subtitles=ondertitels.srt:force_style='FontSize=20,Outline=1'",
                        '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', out2], cwd=frames)
    if r.returncode != 0:
        # 2) anders als aparte ondertitelspoor (QuickTime/VLC: Weergave -> Ondertitels)
        r = subprocess.run([ff, '-y', '-i', out, '-i', srt, '-c', 'copy', '-c:s', 'mov_text', out2])
    if r.returncode == 0: print('Met ondertitels:', out2)
