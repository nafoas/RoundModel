"""Regularizer: one definition, one sharpness. A TRIAL: his model in .cache is not changed; the result is written
beside it (.cache/one_definition/) for review.

Owner rule 4 (2026-12-24): "The same sharpness everywhere". Owner, 2026-12-26: "well, he has one definition, no? we
sorta established that. There can't be bnuy seams", and on undoing a soft photo's own blur: "Yes, that's fine. He
needs to have one definition and one sharpness for one little bun. Make sure his strands are consistently bnuy".

Each photo but the front photo is brought to the front photo's sharpness, measured as step 1 measures it
(three_maps: the width a photo draws his strands, in mm on him, on his fur seen squarely; his real strands are finer
than every photo, so the width is the photo's sharpness; the front photo's median is the target):
 - a sharper photo is blurred (a round Gaussian; no detail invented);
 - a softer photo has its own blur undone (Richardson-Lucy with a round Gaussian blur, RL_ITER iterations): only the
   strands the photo already has are sharpened, and the result blurred again gives back the photo (reported);
each sized by bisection so the photo's median width is the front photo's, within TOL. A photo the model averages
down (17) is measured as the model uses it, averaged down. Before filtering, a photo's pixels outside him are filled
from his nearest pixel, so his outline does not ring.
His model's fine layer is then recoloured: each fine cell a photo makes takes the change at the photo pixel the
build took there (border_blend's reader, checked against the build), added to the colour the build gave it, so the
build's own seam blend stays exactly as it is. Left exactly as they are: the front photo's cells, his ears and 10's
peets, and every identity cell (dark: his eyes, marks and ear bases, and the dark shadow low on him where he meets the
floor, which may be his back peets; precision protocol: when unsure, leave untouched), with CLEAR_CELLS round them,
the change fading in over that margin. Cells where the reader does not rebuild the build's colour (within 3 levels)
are not changed either. His surface (own, r, keep) is untouched.

    python tools/one_definition.py            # measure, size each photo's filter, write the trial layer
    python tools/one_definition.py --apply    # IN HIS MODEL (owner, 2026-12-26: "Find then apply"): the build
                                              # (seam_optimizer -> fine_surface.build) filters each photo at its
                                              # source, with these sizes and this weight (for_build)
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pixel_models as px  # noqa: E402
import fine_surface as fs  # noqa: E402

OUT = px.CACHE / "one_definition"
REPORT = Path(__file__).resolve().parent.parent / "data/scene/overlay/one_definition.json"
TOL = 0.01            # each photo's median strand width within 1% of the front photo's
RL_ITER = 15          # Richardson-Lucy iterations (as the trial the owner saw)
RL_MAX_PX = 0.65      # the largest blur undone (beyond it the measure turns back up: ringing)
BLUR_MAX_PX = 4.0
CLEAR_CELLS = 6       # build cells (about 2 mm) kept clear round his ears, peets, identity cells, the front photo


# ------------------------------------------------------------------------------------------- measuring
def _fill_outside(img, seen):
    """The photo's pixels outside him given his nearest pixel's colour (so a filter does not ring at his outline)."""
    iy, ix = ndi.distance_transform_edt(~seen, return_distances=False, return_indices=True)
    return np.asarray(img, np.float64)[iy, ix]


def gauss_psf(sigma):
    r = max(1, int(np.ceil(4 * sigma)))
    y, x = np.mgrid[-r:r + 1, -r:r + 1]
    k = np.exp(-(x * x + y * y) / (2 * sigma * sigma))
    return k / k.sum()


def blur(img, seen, sigma):
    if sigma <= 0:
        return np.asarray(img, np.float64)
    f = _fill_outside(img, seen)
    out = np.stack([ndi.gaussian_filter(f[..., c], sigma) for c in range(f.shape[-1])], -1)
    return np.where(seen[..., None], out, img)


def unblur(img, seen, sigma, n_iter=RL_ITER):
    """The photo's own round blur of `sigma` px undone (Richardson-Lucy), values kept 0..255."""
    from skimage.restoration import richardson_lucy
    if sigma <= 0:
        return np.asarray(img, np.float64)
    f = np.clip(_fill_outside(img, seen) / 255.0, 1e-4, 1.0)
    psf = gauss_psf(sigma)
    out = np.stack([richardson_lucy(f[..., c], psf, num_iter=n_iter, clip=False) for c in range(f.shape[-1])], -1)
    return np.where(seen[..., None], np.clip(out * 255.0, 0, 255), img)


class Measure:
    """Step 1's strand width (three_maps._detail_in_photo) for one photo, its masks and pixel sizes kept, so the
    width of any filtered copy of the photo can be read. `factor` > 1: read as the model uses the photo, averaged
    down over factor-pixel squares (fine_surface.average_down)."""

    def __init__(self, key, factor=1.0):
        import light
        import three_maps as tm
        m = px.load(key)
        self.key, self.m, self.factor, self.tm = key, m, factor, tm
        el_path = px.CACHE / (f"l0_elements_{key}.npz" if key != "anchor" else "l0_anchor_elements.npz")
        el = np.load(el_path)["el"]
        ok = m["seen"] & np.isin(el, (light.FUR,)) & (np.nan_to_num(m["cos"]) >= tm.DETAIL_COS)
        self.ok = ndi.binary_erosion(ok, iterations=3)
        X = px.room(m, px.place(m, px.his_box()))
        self.mm = np.linalg.norm(np.gradient(X, axis=1), axis=-1) * 10.0
        if factor > 1.0:
            from PIL import Image
            H, W = m["seen"].shape
            self.small = (max(1, int(round(W / factor))), max(1, int(round(H / factor))))
            def down(a, how):
                return np.asarray(Image.fromarray(np.asarray(a, np.float32)).resize(self.small, how), np.float64)
            self._down = down
            self.ok_s = down(self.ok.astype(np.float32), Image.BOX) > 0.999
            self.mm_s = down(np.nan_to_num(self.mm), Image.BOX) * factor
            self.seen_w = down(m["seen"].astype(np.float32), Image.BOX)

    def width(self, rgb):
        """Median strand width (mm on him) of the photo with these colours, on his fur seen squarely."""
        from PIL import Image
        Lum = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]
        ok, mm = self.ok, self.mm
        if self.factor > 1.0:
            num = self._down(np.where(self.m["seen"], Lum, 0.0), Image.BOX)
            Lum = np.where(self.seen_w > 1e-6, num / np.maximum(self.seen_w, 1e-6), 0.0)
            ok, mm = self.ok_s, self.mm_s
        base = Lum - ndi.gaussian_filter(Lum, 4.0)
        gy, gx = np.gradient(base)
        lap = ndi.laplace(base)
        W = self.tm.DETAIL_WIN_PX
        ell = np.sqrt(ndi.gaussian_filter(gx * gx + gy * gy, W) / np.maximum(ndi.gaussian_filter(lap * lap, W), 1e-9))
        v = ok & np.isfinite(mm) & (mm > 0)
        return float(np.median(np.pi * ell[v] * mm[v]))


def target_mm():
    return Measure("anchor").width(px.load("anchor")["rgb"].astype(float))


def size_filter(key, target, factor=1.0):
    """The filter that brings photo `key` to `target` mm: ("none" | "blur" | "unblur", sigma px, widths)."""
    meas = Measure(key, factor)
    rgb = meas.m["rgb"].astype(float)
    seen = meas.m["seen"]
    w0 = meas.width(rgb)
    rep = dict(width_mm_before=round(w0, 4), target_mm=round(target, 4), averaged_down_by=round(factor, 2))
    if abs(w0 / target - 1) <= TOL:
        return dict(rep, kind="none", sigma_px=0.0, width_mm_after=round(w0, 4))
    lum = (0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2])[..., None]
    if w0 < target:
        kind, lo, hi = "blur", 0.0, BLUR_MAX_PX
        f = lambda s: meas.width(np.repeat(blur(lum, seen, s), 3, -1))           # noqa: E731
    else:
        kind, lo, hi = "unblur", 0.0, RL_MAX_PX
        f = lambda s: meas.width(np.repeat(unblur(lum, seen, s), 3, -1))         # noqa: E731
    w_hi = f(hi)
    if (kind == "blur" and w_hi < target) or (kind == "unblur" and w_hi > target):
        return dict(rep, kind=kind, sigma_px=hi, width_mm_after=round(w_hi, 4), not_reached=True)
    w = w0
    for _ in range(14):
        mid = 0.5 * (lo + hi)
        w = f(mid)
        if abs(w / target - 1) <= TOL / 2:
            lo = hi = mid
            break
        if (w < target) == (kind == "blur"):
            lo = mid
        else:
            hi = mid
    s = 0.5 * (lo + hi)
    out = np.repeat(blur(lum, seen, s) if kind == "blur" else unblur(lum, seen, s), 3, -1)
    rep = dict(rep, kind=kind, sigma_px=round(s, 4), width_mm_after=round(meas.width(out), 4))
    if kind == "unblur":                                          # blurred again: how close to the photo
        back = blur(out[..., :1], seen, s)[..., 0]
        err = np.abs(back - lum[..., 0])[meas.ok]
        rep["blurred_again_vs_photo_levels"] = dict(median=round(float(np.median(err)), 3),
                                                    p99=round(float(np.percentile(err, 99)), 3))
    return rep


def the_filter(rep):
    kind, s = rep["kind"], float(rep["sigma_px"])
    if kind == "blur":
        return lambda img, seen: blur(img, seen, s)
    if kind == "unblur":
        return lambda img, seen: unblur(img, seen, s)
    return None


# ------------------------------------------------------------------------------------------- the trial layer
def kept_weight(z):
    return kept_weight_of(z["own"], z["lab"])


def kept_weight_of(own, lab):
    """Per build cell, how much of the change it takes: 0 on the front photo's cells, his ears and 10's peets and
    every identity cell, rising to 1 over CLEAR_CELLS round them. `own`, `lab`: the build's final grid."""
    import seam_optimizer as so
    wm = np.load(px.CACHE / "who_makes_what.npz")
    g = np.load(px.CACHE / "placed_grids.npz")
    up = np.degrees(np.arcsin(px.cell_dirs()[..., 1]))
    ident = so.identity_cells(lab)
    base = wm["ears"] | g["peets_10"] | (own == 0) | ident
    dist = ndi.distance_transform_edt(~base)
    return np.clip(dist / CLEAR_CELLS, 0.0, 1.0), base, dict(
        ears_and_peets_cells=int((wm["ears"] | g["peets_10"]).sum()),
        identity_cells_kept=int(ident.sum()),
        of_them_low_on_him_below_minus_30_deg=int((ident & (up <= -30.0)).sum()))


def fine_weight(w_c, base_c):
    """The kept weight on the fine grid: spread between cell centres, exactly 0 on every kept build cell."""
    F = fs.F
    w_f = np.clip(fs.upsample(w_c, np.ones(w_c.shape, bool)), 0, 1)
    w_f[np.repeat(np.repeat(base_c, F, 0), F, 1)] = 0.0
    return w_f


def applied():
    """True once the owner has put his one sharpness into his model (--apply)."""
    if not REPORT.exists():
        return False
    return bool(json.loads(REPORT.read_text()).get("applied", False))


def for_build(own, lab):
    """What the build needs (fine_surface.build's `sharp`): each photo's filter, as sized in the report, and the
    kept weight on the fine grid from the build's own final grid."""
    rep = json.loads(REPORT.read_text())
    filters = {k: f for k, p in rep["photos"].items() if (f := the_filter(p)) is not None}
    w_c, base_c, rep_kept = kept_weight_of(own, lab)
    return dict(filters=filters, weight=fine_weight(w_c, base_c),
                report=dict(applied=rep.get("applied"), target_strand_width_mm=rep["target_strand_width_mm"],
                            filters={k: dict(kind=p["kind"], sigma_px=p["sigma_px"],
                                             width_mm_after=p["width_mm_after"]) for k, p in rep["photos"].items()},
                            kept=rep_kept))


def run(keys_to_do=None):
    import border_blend as bb
    t0 = time.time()
    fine, z = bb.load_model()
    keys = [str(k) for k in fine["keys"]]
    centre = np.asarray(fine["centre"], float)
    box = px.his_box()
    moves = {k: np.array(v) for k, v in json.loads((px.CACHE / "stage_a_moves.json").read_text())["moves"].items()}
    F = fs.F
    tgt = target_mm()
    print(f"  the front photo's sharpness: {tgt:.4f} mm", flush=True)
    w_c, base_c, rep_kept = kept_weight(z)
    w_f = fine_weight(w_c, base_c)
    out = {k: v for k, v in fine.items()}
    new_p = fine["rgb_photo"].copy()
    new_b = fine["rgb_fullbright"].copy()
    report = dict(trial_only=True, target_strand_width_mm=round(tgt, 4), kept=rep_kept, photos={},
                  parameters=dict(tol=TOL, rl_iter=RL_ITER, rl_max_px=RL_MAX_PX, clear_cells=CLEAR_CELLS,
                                  ))
    for k in keys_to_do or [k for k in keys if k != "anchor"]:
        i = keys.index(k)
        cells = fine["keep"] & (fine["own"] == i)
        if not cells.any():
            continue
        rr, cc = np.nonzero(cells)
        S = bb.photo_on_fine(k, rr.min(), rr.max(), centre, box, moves)
        rep = size_filter(k, tgt, S["averaged_down_by"])
        filt = the_filter(rep)
        changed = 0
        if filt is not None:
            seen = S["seen"]
            fp, fb_ = filt(S["raw_p"], seen), filt(S["raw_b"], seen)
            if S["averaged_down_by"] > 1.0:
                fp = fs.average_down(fp, seen, S["averaged_down_by"])
                fb_ = fs.average_down(fb_, seen, S["averaged_down_by"])
            # only cells where the reader agrees with the build (the build's colour rebuilt within 3 levels from the
            # photo pixel the reader finds there, the build's seam blend spread as the build spreads it): elsewhere
            # which pixel the build took is not known, so no change
            gp, gb, okr = bb.built_change_spread(S, fine, i, rr, cc, z["own"] == i)
            lp, lb, _, _ = bb.raw_colours(S, rr, cc)
            dp = np.abs(fs.rgb_of(np.nan_to_num(lp) + gp).astype(int) - fine["rgb_photo"][rr, cc].astype(int)).max(1)
            db = np.abs(fs.rgb_of(np.nan_to_num(lb) + gb).astype(int) - fine["rgb_fullbright"][rr, cc].astype(int)).max(1)
            agree = okr & (dp <= 3) & (db <= 3)
            rep["reader_disagrees_cells"] = int((~agree).sum())
            rep["reader_disagrees_cells_taking_a_change"] = int((~agree & (w_f[rr, cc] > 0)).sum())
            src = S["src"][rr, cc]
            ok = (src >= 0) & agree
            sy, sx = src[ok] // S["W"], src[ok] % S["W"]
            r_, c_ = rr[ok], cc[ok]
            w = w_f[r_, c_][:, None]
            for arr, new, raw, filt_img in (("rgb_photo", new_p, S["col_p"], fp), ("rgb_fullbright", new_b, S["col_b"],
                                                                                   fb_)):
                d = fs.lab_of(filt_img[sy, sx]) - fs.lab_of(raw[sy, sx])
                lab = fs.lab_of(fine[arr][r_, c_].astype(float)) + w * d
                move = (w[:, 0] > 0) & np.any(np.abs(w * d) > 0.05, -1)
                new[r_[move], c_[move]] = fs.rgb_of(lab[move])
            changed = int(np.any(new_b[rr, cc] != fine["rgb_fullbright"][rr, cc], -1).sum())
        rep["fine_cells"] = int(cells.sum())
        rep["fine_cells_changed_fullbright"] = changed
        report["photos"][k] = rep
        print(f"  {k}: {rep} ({time.time() - t0:.0f}s)", flush=True)
    out["rgb_photo"], out["rgb_fullbright"] = new_p, new_b
    Fk = np.repeat(np.repeat(base_c, F, 0), F, 1)
    report["kept_fine_cells_identical"] = bool(np.array_equal(new_p[Fk], fine["rgb_photo"][Fk]) and
                                               np.array_equal(new_b[Fk], fine["rgb_fullbright"][Fk]))
    report["his_surface_unchanged"] = True
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT / "optimized_fine.npz", **out)
    return report


def main(argv) -> int:
    if "--apply" in argv:
        rep = json.loads(REPORT.read_text())
        rep["applied"] = True
        rep["applied_by"] = 'owner, 2026-12-26: "Find then apply" (after the trial and its unchanged patches found)'
        REPORT.write_text(json.dumps(rep, indent=1) + "\n")
        print("applied: the build now gives him one sharpness (run tools/seam_optimizer.py --reuse-a)")
        return 0
    was = json.loads(REPORT.read_text()) if REPORT.exists() else {}
    rep = run([a for a in argv if not a.startswith("--")] or None)
    for key in ("applied", "applied_by"):                         # a new trial keeps the owner's switch as it is
        if key in was:
            rep[key] = was[key]
    REPORT.write_text(json.dumps(rep, indent=1) + "\n")
    print(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
