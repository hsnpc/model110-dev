"""Offline two-component observer, given only a mono waveform, sample rate and query sample positions."""
import numpy as np

TWOPI = 2 * np.pi
MAX_H = 6


def carrier(x, sr):
    """Select a harmonic comb from a fixed-length prefix, independently of any tuning grid."""
    nfft = 1 << (8 * len(x) - 1).bit_length()
    a = abs(np.fft.rfft(x * np.hanning(len(x)), nfft))
    hz = sr / nfft
    peak = np.flatnonzero((a[1:-1] > a[:-2]) & (a[1:-1] >= a[2:])) + 1
    peak = peak[(peak * hz > 27) & (a[peak] > .04 * a.max())]
    if not len(peak):
        return 0.
    strongest = peak[np.argsort(a[peak])[-12:]]
    guesses = np.unique((strongest[:, None] * hz / np.arange(1, 7)).ravel())
    guesses = guesses[(guesses > 26) & (guesses < 3300)]
    if not len(guesses):
        return 0.
    mult = np.arange(1, 9)
    target = guesses[:, None, None] * mult[None, :, None]
    diff = abs(target - peak * hz)
    width = np.maximum(4., target * .018)
    weight = (a[peak] / a.max()) ** .65
    strength = np.max(weight * np.exp(-.5 * (diff / width) ** 2), axis=2)
    scores = np.sum(strength / mult ** .65, axis=1)
    return guesses[np.argmax(scores)]


def partials(x, sr, f):
    """Causal complex projections. Each row is timestamped at the end of its own Hann window."""
    k = np.arange(1, MAX_H+1)
    n = max(40, int(round(5 * sr / f)))
    step = max(1, int(min(.005, 1.25 / f) * sr))
    frames = np.lib.stride_tricks.sliding_window_view(x, n)[::step]
    w = -1j * TWOPI * f * k / sr
    projected = frames.copy() @ (np.hanning(n)[:, None] * np.exp(np.arange(n)[:, None] * w))
    start = np.arange(len(frames)) * step
    return start+n, projected * np.exp(start[:, None] * w), step / sr


def fit(z, dt, f, stretch):
    """Estimate the rank-two shift of several short, overlapping complex partial histories."""
    n, h = z.shape
    lags = np.rint(np.linspace(0, .43 * n, 6)).astype(int)
    idx = lags[:, None] + np.arange(n-lags[-1]-1)
    # Input matrices have shape (harmonics, time lags, observations).
    a = z[idx].transpose(2, 0, 1).copy()
    b = z[idx+1].transpose(2, 0, 1).copy()
    t = a.conj().transpose(0, 2, 1)
    cov = a @ t
    vals, vec = np.linalg.eigh(cov)
    energy = vals[:, -1]
    ok = ((energy >= 1.e-4 * energy.max()) & (vals[:, -2] >= .01 * energy)
          & (vals[:, -3] <= .05 * vals[:, -2]))
    indices = np.flatnonzero(ok)
    if len(indices) < 2:
        return None
    u = vec[indices, :, -2:]
    op = u.conj().transpose(0, 2, 1) @ (b[indices] @ t[indices]) @ u
    op /= np.maximum(vals[indices, None, -2:], 1.e-24)
    roots = np.linalg.eigvals(op)
    shift = np.angle(roots) / (TWOPI * dt)
    k = (indices+1)[:, None]
    order = np.sort(shift / k, axis=1)
    decay = np.log(abs(roots) + 1.e-24) / dt
    keep = np.all(abs(decay) < 12., axis=1) & np.all(abs(order) < .05 * f, axis=1)
    keep &= (order[:, 1]-order[:, 0]) * k[:, 0] * n * dt > .30
    if keep.sum() < 2:
        return None
    pos = 1200*np.log2(1 + order[keep]/f)
    # Model the first-order dependence of partial cents on k^2 - 1.
    # Fit the two components independently. Require three supported orders
    # to constrain the slope before extrapolating to the fundamental.
    if stretch and len(pos) >= 3:
        x = k[keep].astype(float)**2 - 1
        i, j = np.triu_indices(len(x), 1)
        slopes = (pos[j] - pos[i]) / (x[j] - x[i])
        beta = np.clip(np.median(slopes, axis=0), 0., .7)
        intercepts = pos - beta * x
        inside = np.all(abs(intercepts - np.median(intercepts, axis=0)) <= .95, axis=1)
        if inside.sum() >= 3 and x[inside].min() <= 8:
            return np.median(intercepts[inside], axis=0), int(inside.sum())
    distance = np.max(abs(pos[:, None, :] - pos[None, :, :]), axis=2)
    support = distance <= 1.8
    group = support[np.argmax(support.sum(axis=1))]
    if group.sum() < 2:
        return None
    return np.median(pos[group], axis=0), int(group.sum())


def analyze(pcm, sr, stops, stretch=False):
    """Return two line estimates and a moving-line estimate, all Hz. Zero means unresolved."""
    table = np.zeros((len(stops), 4))
    x = np.asarray(pcm, float)
    block = int(.005 * sr)
    # The first 5 ms block with appreciable energy marks the earliest acoustic input.
    rms = np.mean(x[:len(x)//block*block].reshape(-1, block)**2, axis=1)
    active = np.flatnonzero(rms > 1.e-7)
    if not len(active):
        return table
    first = block * int(active[0])
    stop = first + round(.19 * sr)
    if stop > len(x):
        return table
    f = carrier(x[first:stop], sr)
    if not f:
        return table
    ends, z, dt = partials(x[first:], sr, f)
    width = int(np.ceil(np.clip(19/f, .21, .40) / dt))
    initial, recent = [], []
    anchor = None
    for i, end in enumerate(stops):
        if end < stop:
            continue
        j = ends.searchsorted(end-first, side='right')
        if j < width:
            continue
        view = fit(z[j-width:j], dt, f, stretch)
        if view is None:
            recent = []
            continue
        pos, votes = view
        table[i, :2] = f * np.exp2(pos/1200)
        table[i, 3] = votes
        if anchor is None:
            if initial and np.max(abs(pos-initial[-1])) > 1.5:
                initial = []
            initial.append(pos)
            if len(initial) >= 3:
                anchor = np.median(initial, axis=0)
            continue
        displacement = abs(pos-anchor)
        moving = int(np.argmax(displacement))
        fixed = 1-moving
        if stretch:
            # A string crossing the stationary component may exchange order.
            # Keep the unique stationary match, regardless of its current rank.
            edges = abs(pos[:,None] - anchor) <= 1.25
            if edges.sum() != 1:
                recent = []
                continue
            row, fixed = np.unravel_index(np.argmax(edges), edges.shape)
            moving = 1-row
        if abs(pos[moving]-anchor[1-fixed]) < 3 or abs(pos[1-moving]-anchor[fixed]) > 1.25:
            recent = []
            continue
        recent.append((moving, fixed))
        if len(recent) >= 2 and recent[-1] == recent[-2]:
            table[i, 2] = table[i, moving]
    return table
