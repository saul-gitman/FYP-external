"""python -m aerosim sweep: one-input sweeps (CSV), their error messages, the pore-size modes."""

import csv
import sys

import pytest

from aerosim.__main__ import RESULTS, sweep, sweep_input


def rows(path):
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def test_k_wall_sweep_gives_the_hand_numbers_at_the_default(tmp_path):
    path = sweep_input(["solid.k_wall=1:7:3"], tmp_path)  # 1, 4, 7 W/m·K
    r = rows(path)
    assert path.name == "sweep_solid_k_wall.csv" and len(r) == 3
    assert r[1]["k_wall_W_mK"] == "4" and r[1]["solid_method"] == "formula"
    assert float(r[1]["total_trans_mW_mK"]) == pytest.approx(61.3, abs=0.05)
    assert float(r[1]["total_par_mW_mK"]) == pytest.approx(96.8, abs=0.05)


def test_held_input_changes_the_run_and_the_file_name(tmp_path):
    path = sweep_input(["structure.pressure=50:101.325:2", "solid.k_wall=61.4"], tmp_path)
    assert path.name == "sweep_structure_pressure_k_wall61.4.csv"
    assert float(rows(path)[1]["total_trans_mW_mK"]) == pytest.approx(571.0, abs=0.05)
    assert not (tmp_path / "sweep_structure_pressure.csv").exists()  # default run not overwritten


def test_no_plot_without_matplotlib(tmp_path, monkeypatch, capsys):
    monkeypatch.setitem(sys.modules, "matplotlib", None)  # import matplotlib → ImportError
    sweep_input(["structure.T=290:310:2"], tmp_path)
    assert "matplotlib is not installed" in capsys.readouterr().out
    assert not list(tmp_path.glob("*.png"))


def test_pore_size_sweep_holds_t_pitch_or_phi(tmp_path):
    sweep(tmp_path)  # the no-argument sweep, modes A (t), B (pitch), C (φ)
    modes = {(r["mode"], float(r["d_um"])): r for r in rows(tmp_path / "sweep.csv")}
    for hold, mode, span in (("t", "A", "5:500:3:log"), ("pitch", "B", "20:30:3")):
        for r in rows(sweep_input([f"structure.d={span}", f"hold={hold}"], tmp_path)):
            a = modes[(mode, float(r["d_um"]))]  # these pore sizes are in both sweeps
            assert (r["t_um"], r["phi"]) == (a["t_um"], a["phi"])
    c = rows(sweep_input(["structure.d=5:500:3:log", "hold=phi"], tmp_path))
    assert {r["phi"] for r in c} == {modes[("C", 5.0)]["phi"]}


def test_no_argument_sweep_is_unchanged(tmp_path):
    sweep(tmp_path)
    new, old = rows(tmp_path / "sweep.csv"), rows(RESULTS / "sweep.csv")
    assert len(new) == len(old) == 22 and new[0].keys() == old[0].keys()
    geometry = ("mode", "d_um", "t_um", "phi")
    assert [[r[k] for k in geometry] for r in new] == [[r[k] for k in geometry] for r in old]


def test_coupled_method_is_not_added_twice(tmp_path):
    args = ["structure.px_per_cell=10:12:2", "structure=honeycomb_defects", "solid=pixel_fv"]
    for r in rows(sweep_input(args, tmp_path)):  # tiny pictures: fast
        assert "Gas conduction not added" in r["note"]
        paths = sum(float(r[f"{k}_trans_mW_mK"]) for k in ("solid", "radiation", "convection"))
        assert float(r["total_trans_mW_mK"]) == pytest.approx(paths, abs=1e-3)


@pytest.mark.parametrize(
    "args,message",
    [
        (["solid.nope=1:2"], "solid/formula has no input 'nope'"),
        (["foo.k_wall=1:2"], "unknown row 'foo'"),
        (["structure.cracks=0:15"], "no input 'cracks'"),  # needs structure=honeycomb_defects
        (["solid.k_wall=1:2", "hold=t"], "only to a structure.d sweep"),
        (["structure.d=5:500:3", "hold=pitch"], "hold=pitch needs d"),
        (["solid.k_wall=0:10:5:log"], "log sweep"),
        (["solid.k_wall=1:2:3:4"], "expected LO:HI"),
        (["solid.k_wall=1"], "say what to sweep"),  # a held value alone sweeps nothing
        (["structure.T=290:310:2", "structure.T=300"], "cannot also be held"),
        (["structure.T=290:310:2", "solid.nope=3"], "no input 'nope'"),
        (["solid=pixel_fv"], "say what to sweep"),
    ],
)
def test_bad_sweep_is_refused_with_a_clear_message(tmp_path, args, message):
    with pytest.raises(ValueError, match=message):
        sweep_input(args, tmp_path)
    assert not list(tmp_path.iterdir())  # nothing written
