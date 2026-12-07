"""Independent CAD output checks and synthetic earthwork account; Python stdlib."""
import argparse
import csv
import json
import math
import re
from collections import Counter
from pathlib import Path

FIXED = "e57dc2778e8c331652b85c6b7e018c24b600fafd"
TREE = "920b9995b0d0fdd8d83613e5c204e2b1fd1ebdb4"
MODELS = ("A", "B", "C", "B_wide_stage")


def stl_measure(source):
    """Recheck STL geometry independently of the shipped validator."""
    vertices = [tuple(map(float, row.split())) for row in
                re.findall(r"^\s*vertex\s+([^\n]+)$", source, flags=re.M)]
    if not vertices or len(vertices) % 3 or not all(
        len(v) == 3 and all(math.isfinite(n) for n in v) for v in vertices
    ):
        raise ValueError("malformed vertices")
    minimum = [min(v[i] for v in vertices) for i in range(3)]
    maximum = [max(v[i] for v in vertices) for i in range(3)]
    if minimum != [0, -4000, -2000] or maximum != [20000, 4000, 0]:
        raise ValueError("unexpected CAD envelope (mm)")
    # Use a reference point inside the height interval rather than origin.
    origin = (10_000, 0, -1_000)
    edges = Counter()
    terms = []
    for triangle in zip(vertices[::3], vertices[1::3], vertices[2::3]):
        a, b, c = triangle
        for u,v in ((a,b),(b,c),(c,a)):
            edges[(u,v)] += 1
        u,v,w = [tuple(val - center for val,center in zip(pt,origin)) for pt in triangle]
        cross = tuple(v[(j+1)%3]*w[(j+2)%3] - v[(j+2)%3]*w[(j+1)%3] for j in range(3))
        terms.append(sum(u[j]*cross[j] for j in range(3)))
        ab,ac = [tuple(p[j]-a[j] for j in range(3)) for p in (b,c)]
        if not any(ab[(j+1)%3]*ac[(j+2)%3] != ab[(j+2)%3]*ac[(j+1)%3] for j in range(3)):
            raise ValueError("degenerate triangle")
    if any(n != 1 or edges[(v,u)] != 1 for (u,v),n in edges.items()):
        raise ValueError("open, incorrectly wound or nonmanifold mesh")
    result = math.fsum(terms)/6e9
    if result <= 0:
        raise ValueError("nonpositive oriented volume")
    return result, len(terms)


def load_measurements(directory):
    with (directory/"volumes.csv").open() as stream:
        reference = {r["model"]: float(r["bank_excavation_m3"]) for r in csv.DictReader(stream)}
    if set(reference) != set(MODELS):
        raise ValueError("missing or extra fixed comparison row")
    audit = {}
    for k in MODELS:
        raw = (directory/f"{k}.stl").read_text()
        volume, triangles = stl_measure(raw)
        if not math.isclose(volume, reference[k], abs_tol=1e-7, rel_tol=0):
            raise ValueError(f"{k}: fixed baseline mismatch")
        faults = {
            "missing_triangle": re.sub(r"facet normal.*?endfacet", "", raw, 1, re.S),
            "inverted_winding": re.sub(r"(outer loop\n\s*)(vertex[^\n]+)(\n\s*)(vertex[^\n]+)", r"\1\4\3\2", raw),
        }
        for fault,value in faults.items():
            try:
                stl_measure(value)
            except ValueError:
                continue
            raise ValueError(f"undetected fault: {k} {fault}")
        audit[k] = {"bank_m3": volume, "stl_triangles": triangles,
                    "signed_residual_m3": volume-reference[k], "faults_rejected": len(faults)}
    return audit


def finite_nonnegative(*values):
    if not all(math.isfinite(v) and v >= 0 for v in values):
        raise ValueError("expected nonnegative finite values")


def scenarios(b_final, b_interim):
    """Project two same-finish synthetic schedules; no historical productivity inferred."""
    finite_nonnegative(b_final,b_interim)
    if not 0 < b_interim < b_final:
        raise ValueError("inconsistent stage volumes")
    # Common source/destination assumptions, routes are illustrative not a site survey.
    # Components: loaded horizontal distance, cumulative loaded rise, empty-return distance.
    # Neither the metres above nor the arbitrary coefficients are time or labor rates.
    early = b_interim
    trim = b_final-b_interim
    direct = (14.0, 2.0, 14.0)
    cases = {
        "access_favors_temporary_rib": ((11.0,1.6,11.0),(22.0,2.4,22.0)),
        "same_main_access": ((14.0,2.0,14.0),(22.0,2.4,22.0)),
        "shorter_but_steeper": ((11.0,2.1,11.0),(22.0,2.4,22.0)),
        "early_detour": ((18.0,2.2,18.0),(22.0,2.4,22.0)),
    }

    def moments(volumes, routes):
        if len(volumes) != len(routes):
            raise ValueError("stage count mismatch")
        for volume, route in zip(volumes,routes):
            finite_nonnegative(volume,*route)
        return [math.fsum(q*r[i] for q,r in zip(volumes,routes)) for i in range(3)]

    rows = {}
    base = moments((early,trim),(direct,direct))
    for key,(first,last) in cases.items():
        staged = moments((early,trim),(first,last))
        diffs = [y-x for x,y in zip(base,staged)]
        # Index excludes empty travel and finish labor: not effort, energy or workdays.
        proxy = {str(w): diffs[0]+w*diffs[1] for w in (0,5,20,50)}
        rows[key] = {"staged_route_m": [first,last], "staged_m3_m": staged,
                     "delta_m3_m": diffs, "loaded_index_delta": proxy,
                     "break_even_early_horizontal_m": (base[0]-trim*last[0])/early}
    return {"phase_bank_m3": [early,trim], "final_bank_m3": b_final,
            "direct_route_m_both_batches": direct, "direct_m3_m": base,
            "metric_order": ["loaded_horizontal","loaded_positive_rise","empty_return_volume_weighted_proxy"],
            "scenarios": rows}


def soil(bank, swell, usable_fraction, compaction_ratio, receivers):
    finite_nonnegative(bank,swell,usable_fraction,compaction_ratio,*receivers)
    if swell < 1 or not (0<=usable_fraction<=1 and 0<compaction_ratio<=1):
        raise ValueError("invalid conversion rate")
    supply = bank*usable_fraction*compaction_ratio
    sum_demand = sum(receivers)
    return {"bank_m3":bank,"loose_m3":bank*swell,"unusable_bank_equiv_m3":bank*(1-usable_fraction),
            "usable_compacted_m3":supply,"compacted_target_m3":sum_demand,
            "surplus_compacted_m3":max(0,supply-sum_demand),
            "shortfall_compacted_m3":max(0,sum_demand-supply)}


def sensitivity(values):
    # Three starting surfaces; fixed base and a synthetic rectangular upper clip.
    # Below-datum plane removes the original shallow side taper; above adds a vertical
    # prism over the 8 x 20 m clip. This artificial clip is not reconstruction.
    offsets = (-.20,0,.20)
    soil_cases = {"low": (1.10,.65,.85), "reference": (1.20,.85,.90), "high": (1.35,.95,.98)}
    demands = (140,45,12)  # invented compacted deposits: bank, platform, building base
    out = {}
    for dz in offsets:
        correction = (20*8*dz if dz>=0 else -20*(8*(-dz) - (1.5/2)*dz**2))
        out[str(dz)] = {form: {name:soil(bank+correction,*factors,demands)
                              for name,factors in soil_cases.items()}
                        for form,bank in values.items() if form in ("A","B","C")}
    return {"start_plane_offset_m": offsets,"conversion_factor_order":["swell","usable","compacted_per_usable_bank"],
            "conversion_factors": soil_cases,"receiver_order":["bank","platform","building"],
            "receiver_compacted_targets_m3": demands,"scenarios": out}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("geometry", type=Path)
    args = ap.parse_args()
    audit = load_measurements(args.geometry)
    volumes = {k:v["bank_m3"] for k,v in audit.items()}
    print(json.dumps({"fixed_git_head": FIXED,"fixed_git_tree": TREE,"CAD": audit,
                      "haul":scenarios(volumes["B"],volumes["B_wide_stage"]),
                      "soil":sensitivity(volumes)},ensure_ascii=False,indent=2,allow_nan=False))


if __name__ == "__main__":
    main()
