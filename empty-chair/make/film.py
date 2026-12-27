"""Makes the finished film, or a few test frames, from the key views.

    python film.py KEYS_DIR LIB_DIR MUSIC.wav OUT.mp4 [FROM TO]     seconds; the whole film if left out
    python film.py KEYS_DIR LIB_DIR test OUT_DIR SECONDS...

LIB_DIR holds warp.so, splat.so and garamond.ttf (EB Garamond Medium).
"""
import os
import subprocess
import sys
import wave
from concurrent.futures import ProcessPoolExecutor

import cv2

import frame
from timeline import FPS, SHOTS, TOTAL


def start(keys, lib):
    """Sets up each worker."""
    frame.KEYS, frame.LIB = keys, lib
    if os.environ.get('DRAFT') == '1':  # drafts have only the first and last view of each shot
        for s in SHOTS.values():
            s['keys'] = 2


def frame_at(seconds):
    return round(float(seconds) * FPS)


def save_tests(pool, seconds, folder):
    os.makedirs(folder, exist_ok=True)
    for s, x in zip(seconds, pool.map(frame.frame, map(frame_at, seconds))):
        cv2.imwrite(os.path.join(folder, f'{float(s):05.2f}.png'), x[..., ::-1])


def encode(music, part, first, last):
    """Starts ffmpeg, which takes raw frames on its input pipe."""
    with wave.open(music) as w:
        if w.getnframes() / w.getframerate() < last / FPS - .02:
            sys.exit('The music is shorter than the film')
    return subprocess.Popen([
        'ffmpeg', '-y', '-loglevel', 'error',
        '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{frame.W}x{frame.H}', '-r', str(FPS), '-i', '-',
        '-ss', str(first / FPS), '-t', str((last - first) / FPS), '-i', music,
        '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
        '-c:v', 'libx264', '-profile:v', 'high', '-level', '4.1', '-preset', 'slow',
        '-crf', '18', '-maxrate', '14M', '-bufsize', '28M', '-g', str(FPS * 2), '-aq-mode', '3',
        '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv',
        '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', part], stdin=subprocess.PIPE)


if __name__ == '__main__':
    if len(sys.argv) < 5 or (sys.argv[3] != 'test' and len(sys.argv) not in (5, 7)):
        sys.exit(__doc__)
    keys, lib, music, out, *seconds = sys.argv[1:]
    workers = int(os.environ.get('WORKERS', os.cpu_count()))
    with ProcessPoolExecutor(workers, initializer=start, initargs=(keys, lib)) as pool:
        if music == 'test':
            save_tests(pool, seconds, out)
            sys.exit()
        first, last = map(frame_at, seconds) if seconds else (0, TOTAL)
        part = os.path.splitext(out)[0] + '.part.mp4'
        ffmpeg = encode(music, part, first, last)
        for n, x in enumerate(pool.map(frame.frame, range(first, last), chunksize=6)):
            ffmpeg.stdin.write(x.tobytes())
            if n % 48 == 0:
                print(f'frame {n} of {last - first}', flush=True)
    ffmpeg.stdin.close()  # after the workers have gone: they hold copies of this pipe, and ffmpeg waits for the last to close
    if ffmpeg.wait():
        sys.exit('ffmpeg could not make the video')
    os.replace(part, out)
