"""Efectos de sonido sintetizados (sin archivos externos ni derechos de autor).

Todos devuelven float32 mono a SR=24000, con pico ~1.0.
Uso: pista = mezclar(eventos, duracion) con eventos = [(tiempo, "nombre", volumen), ...]
"""
import numpy as np

SR = 24000
_rng = np.random.default_rng(7)


def _t(d):
    return np.arange(int(d * SR)) / SR


def _norm(x):
    return (x / (np.abs(x).max() + 1e-9)).astype(np.float32)


def _paso_banda(x, centros, ancho=0.6, trozo=1024):
    """Filtro paso banda que se mueve: 'centros' = frecuencia central por trozo (Hz)."""
    out = np.zeros(len(x) + 3 * trozo)
    ven = np.hanning(trozo * 2)
    for i, c in enumerate(centros):
        s = i * trozo
        seg = x[s:s + 2 * trozo]
        if len(seg) < 2 * trozo:
            seg = np.pad(seg, (0, 2 * trozo - len(seg)))
        F = np.fft.rfft(seg * ven)
        f = np.fft.rfftfreq(2 * trozo, 1 / SR)
        g = np.exp(-0.5 * (np.log((f + 1) / c) / ancho) ** 2)
        out[s:s + 2 * trozo] += np.fft.irfft(F * g)
    return out[:len(x)]


def whoosh(d=0.5):
    t = _t(d)
    ruido = _rng.normal(0, 1, len(t))
    n = len(t) // 1024 + 1
    centros = np.geomspace(500, 4500, n // 2 + 1).tolist() + np.geomspace(4500, 800, n - n // 2).tolist()
    x = _paso_banda(ruido, centros[:n])
    env = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.5
    return _norm(x * env) * 0.8


def impacto(d=1.0):
    t = _t(d)
    f = 35 + 85 * np.exp(-t * 9)
    fase = 2 * np.pi * np.cumsum(f) / SR
    grave = np.sin(fase) * np.exp(-t * 3.5)
    golpe = _rng.normal(0, 1, len(t)) * np.exp(-t * 40)
    golpe = np.convolve(golpe, np.ones(12) / 12, mode="same")
    return _norm(grave + 0.6 * golpe)


def susto(d=1.4):
    """Golpe orquestal disonante, suave (apto para niños)."""
    t = _t(d)
    x = np.zeros_like(t)
    for f in (220.0, 233.08, 311.13, 329.63, 466.16):
        for k in range(1, 6):
            x += np.sin(2 * np.pi * f * k * t * (1 + 0.002 * k)) / k
    env = np.minimum(1, t / 0.01) * np.exp(-t * 2.6)
    agudo = _paso_banda(_rng.normal(0, 1, len(t)), [3000] * (len(t) // 1024 + 1)) * np.exp(-t * 5)
    return _norm(x * env + 0.25 * agudo + 0.8 * impacto(d))


def pop(d=0.12):
    t = _t(d)
    f = 400 + 700 * np.exp(-t * 40)
    return _norm(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 30)) * 0.7


def ding(d=0.9):
    t = _t(d)
    x = np.sin(2 * np.pi * 1318.5 * t) + 0.5 * np.sin(2 * np.pi * 2637 * t) + 0.25 * np.sin(2 * np.pi * 3950 * t)
    return _norm(x * np.exp(-t * 6)) * 0.6


def tic(d=0.02):
    t = _t(d)
    return _norm(np.sin(2 * np.pi * 2400 * t) * np.exp(-t * 300)) * 0.35


def caja(d=0.35):
    """Caja registradora / moneda para cifras de dinero."""
    t = _t(d)
    x = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * a) for f, a in ((2093, 9), (3136, 12), (4186, 15)))
    return _norm(x) * 0.5


def ulular(d=1.1):
    """'Uh-uuuh' de búho."""
    t = _t(d)
    x = np.zeros_like(t)
    for ini, dur, f in ((0.0, 0.22, 410), (0.32, 0.65, 380)):
        m = (t >= ini) & (t < ini + dur)
        tt = t[m] - ini
        env = np.sin(np.pi * tt / dur) ** 0.7
        vib = 1 + 0.015 * np.sin(2 * np.pi * 6 * tt)
        x[m] = (np.sin(2 * np.pi * f * vib * tt) + 0.15 * np.sin(4 * np.pi * f * tt)) * env
    return _norm(x) * 0.7


def subida(d=1.0):
    """Tensión que sube antes de una revelación."""
    t = _t(d)
    f = 200 * (1 + 3 * (t / d) ** 2)
    ton = np.sin(2 * np.pi * np.cumsum(f) / SR)
    ruido = _paso_banda(_rng.normal(0, 1, len(t)), np.geomspace(800, 6000, len(t) // 1024 + 1).tolist())
    env = (t / d) ** 2
    return _norm((0.6 * ton + ruido) * env) * 0.6


def campana(d=2.5):
    """Cuenco tibetano suave."""
    t = _t(d)
    x = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * k) for f, a, k in
            ((528.0, 1.0, 1.4), (1056.5, 0.35, 2.2), (1587.0, 0.18, 3.0), (531.5, 0.6, 1.4)))
    return _norm(x * np.minimum(1, t / 0.01)) * 0.6


EFECTOS = {"campana": campana, "whoosh": whoosh, "impacto": impacto, "susto": susto, "pop": pop, "ding": ding,
           "tic": tic, "caja": caja, "ulular": ulular, "subida": subida}
_cache = {}


def mezclar(eventos, duracion):
    pista = np.zeros(int(duracion * SR) + SR, np.float32)
    for t, nombre, vol in eventos:
        if nombre not in _cache:
            x = EFECTOS[nombre]().copy()
            n = min(len(x), int(0.03 * SR))
            x[-n:] *= np.linspace(1, 0, n, dtype=np.float32)
            _cache[nombre] = x
        x = _cache[nombre]
        s = int(max(0, t) * SR)
        e = min(len(pista), s + len(x))
        pista[s:e] += x[:e - s] * vol
    return pista[:int(duracion * SR)]
