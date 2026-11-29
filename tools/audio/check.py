import sys, subprocess, numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
def load(p):
    raw = subprocess.run(['ffmpeg','-loglevel','error','-i',p,'-f','f32le','-ac','1','-ar','44100','-'],capture_output=True).stdout
    return np.frombuffer(raw, np.float32)
files = sys.argv[2:]
fig, axs = plt.subplots(len(files),1,figsize=(12,2.2*len(files)))
axs = np.atleast_1d(axs)
for ax,f in zip(axs,files):
    x = load(f)
    rms = 20*np.log10(np.sqrt(np.mean(x**2))+1e-9); pk=20*np.log10(np.max(np.abs(x))+1e-9)
    seam = abs(x[0]-x[-1]); typ = np.median(np.abs(np.diff(x)))
    print(f"{f.split('/')[-1]:40s} dur={len(x)/44100:6.2f}s rms={rms:6.1f} pk={pk:5.1f} seam={seam:.4f} typdiff={typ:.4f}")
    ax.specgram(x, NFFT=1024, Fs=44100, noverlap=512, cmap='magma', vmin=-120)
    ax.set_ylim(0, 12000); ax.set_title(f.split('/')[-1], fontsize=8)
plt.tight_layout(); plt.savefig(sys.argv[1], dpi=70)
