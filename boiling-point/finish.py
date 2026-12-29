"""Ink, grade and letter rendered frames. python finish.py EXR_DIR PNG_DIR [a b]  (skips frames already done)"""
import sys, os, cv2, post
d, o = sys.argv[1:3]; a, b = map(int, sys.argv[3:5]) if len(sys.argv) > 4 else (0, 9999); os.makedirs(o, exist_ok=True); cv2.setNumThreads(1)
for f in range(a, min(b, int(round(__import__('timeline').TOTAL*24)))):
    q = f'{o}/{f:04d}.png'
    if os.path.exists(f'{d}/{f:04d}.done') and not os.path.exists(q): cv2.imwrite(q, post.finish(f'{d}/{f:04d}.exr'), [cv2.IMWRITE_PNG_COMPRESSION, 1])
