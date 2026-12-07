"""Simulate the VHF RX interface board with Ansys Nexxim (AEDT Student, batch).

    python sim/run_sim.py            # run Nexxim, then post-process
    python sim/run_sim.py --no-run   # post-process the last run in sim/build/

AEDT draws the plots itself (sim/plots/*.jpg, exported by aedt_run.py). This script only
reads the numbers from each setup's results and writes RESULTS.md.

ADS 2020 was the first choice, but its command-line simulator needs a "Linear Simulator"
license feature that this machine's license does not provide.
"""

import argparse
import csv
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
BUILD = HERE / "build"
PLOTS = HERE / "plots"
AEDT = Path(os.environ.get("ANSYSEMSV_ROOT252", r"C:\Program Files\ANSYS Inc\ANSYS Student\v252\AnsysEM"))
SETUPS = ("DC1", "LNA1", "Tran1")
IMAGES = ("ac_differential", "common_mode", "transient_levels", "vref_power_up")
ADC_FS_PP = 2.88  # CM108B ADC input range, Vpp at 0 dB [CM108B datasheet]
VREF = 1.75
ALPHAS = {"t1": 0.05, "t2": 0.25, "t3": 0.5, "t4": 1.0}
TRAN_RMS = {"6": 0.5, "7": 1.0, "8": 2.83, "9": 6.3}


def run_nexxim():
    BUILD.mkdir(exist_ok=True)
    PLOTS.mkdir(exist_ok=True)
    env = dict(os.environ, SIM_NETLIST=str(HERE / "vhf_rx_interface.sp"), SIM_BUILD=str(BUILD), SIM_PLOTS=str(PLOTS))
    subprocess.run([str(AEDT / "ansysedtsv.exe"), "-ng", "-runscriptandexit", str(HERE / "aedt_run.py")],
                   env=env, check=True, timeout=900)
    status = (BUILD / "aedt_run.log").read_text()
    results = dict(line.split(" ", 2)[1:] for line in status.splitlines() if line.startswith("RESULTS "))
    if "ERROR" in status or set(results) != set(SETUPS):
        sys.exit("AEDT run failed:\n" + status)
    for setup, nxm in results.items():
        subprocess.run([str(AEDT / "sdf2csv.exe"), str(Path(nxm.strip()) / "top.sdf"), "-o", str(BUILD / f"{setup}.csv")],
                       check=True)


def read_csv(setup):
    """One sdf2csv file per setup: a header row, then one row per sweep point."""
    rows = [r for r in csv.reader(open(BUILD / f"{setup}.csv", newline="")) if r]
    out = {}
    for i, name in enumerate(rows[0]):
        try:
            out[name] = np.array([float(r[i]) for r in rows[1:]])
        except ValueError:
            pass
    return out


def db(x):
    return 20 * np.log10(np.maximum(np.abs(x), 1e-15))


def band_edges(freq, mag_db, ref_db):
    """Lowest and highest frequency still within 3 dB of the 1 kHz gain."""
    inside = freq[mag_db >= ref_db - 3]
    return inside.min(), inside.max()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-run", action="store_true")
    if not ap.parse_args().no_run:
        run_nexxim()

    missing = [n for n in IMAGES if not (PLOTS / f"{n}.jpg").exists()]
    if missing:
        sys.exit(f"AEDT did not export plots: {missing}")
    dc, ac, tr = (read_csv(s) for s in SETUPS)
    f = ac["Freq"]
    resp = {k: ac[f"ir(V({k}))"] + 1j * ac[f"ii(V({k}))"] for k in ("t1", "t2", "t3", "t4", "t5")}
    i1k = int(np.argmin(np.abs(f - 1e3)))

    # ---- DC operating point (alpha = 0.5 instance)
    v_tip = dc["V(t3)"][0]
    v_wiper = dc["V(x3.wiper)"][0]
    i_pri = (dc["V(x3.prip)"][0] - dc["V(x3.pa)"][0]) / 115
    # Sanity checks on physics, not on design targets: C2 blocks the bias, no DC through T1.
    assert abs(v_wiper) < 1e-3, v_wiper
    assert abs(i_pri) < 1e-9, i_pri
    assert abs(v_tip - VREF) < 0.01, v_tip

    # ---- AC differential
    ac_rows = []
    for k, a in ALPHAS.items():
        m = db(resp[k])
        lo, hi = band_edges(f, m, m[i1k])
        ac_rows.append((a, m[i1k], abs(resp[k][i1k]), lo, hi))

    # ---- AC common mode (ship ground vs Pi ground)
    cm = db(resp["t5"])
    cm_rows = [(fx, cm[int(np.argmin(np.abs(f - fx)))]) for fx in (50, 1e3, 1e4, 1e5, 1e6)]
    gain_1k_max = db(resp["t4"])[i1k]

    # ---- Transient levels at alpha = 1
    t = tr["time"]
    steady = np.arange(20e-3, 30e-3, 1e-6)  # AEDT's time points are uneven: resample before averaging
    tr_rows = []
    for n, vin in TRAN_RMS.items():
        tip = np.interp(steady, t, tr[f"V(t{n})"])
        ac_tip = tip - tip.mean()
        pp = tip.max() - tip.min()
        tr_rows.append((vin, 1e3 * np.sqrt(np.mean(ac_tip**2)), 1e3 * pp, 100 * pp / ADC_FS_PP))

    # ---- VREF power-up: what the ADC sees is MICIN minus VREF
    diff = tr["V(t10)"] - tr["V(vr10)"]
    pop_peak = np.abs(diff).max()
    i_pk = int(np.argmax(np.abs(diff)))
    tau = t[i_pk:][np.argmax(np.abs(diff[i_pk:]) < pop_peak / np.e)] - t[i_pk]  # 1/e decay time

    # ---- Summary
    g_t = abs(resp["t4"][i1k]) * 23  # divider at alpha = 1 is 1 k / 23 k, so this is everything else
    lines = [
        "# Kết quả mô phỏng PCB giao tiếp VHF RX (v0.2, phương án E2)",
        "",
        "Sinh tự động bởi `python sim/run_sim.py` từ `vhf_rx_interface.sp`, chạy bằng Ansys Nexxim",
        "(AEDT Student 2025 R2, chế độ batch). Đồ thị do AEDT vẽ và xuất ra `plots/`. **Đây là mô phỏng dựa trên datasheet cộng các giả",
        "định dưới đây, chưa thay được việc đo mức thật trên UM380 và thử breadboard** (mục 7 của",
        "[tài liệu khả thi](../../../docs/hardware/line-out-pcb-feasibility.md)).",
        "",
        "## Điểm làm việc DC (α = 0,5)",
        "",
        "| Đại lượng | Giá trị | Nhận xét |",
        "| --- | --- | --- |",
        f"| Điện áp DC trên MICIN | {v_tip:.2f} V | VREF nội của CM108B qua 10 kΩ |",
        f"| DC phía board của C2 (con chạy RV1) | {1e3 * v_wiper:.3f} mV | C2 chặn hết VREF |",
        f"| Dòng DC qua cuộn sơ cấp T1 | {1e9 * i_pri:.3f} nA | Không có DC qua biến áp |",
        "",
        "## Đáp tuyến (nguồn vi sai 1 V trên ngõ loa)",
        "",
        "![AC](plots/ac_differential.jpg)",
        "",
        "Đường cong: t1, t2, t3, t4 ứng với α = 0,05; 0,25; 0,5; 1.",
        "",
        "| α (RV1) | Độ lợi 1 kHz | Mức ra / 1 V vào | Dải −3 dB |",
        "| --- | --- | --- | --- |",
        *[f"| {a:g} | {g:.1f} dB | {1e3 * v:.1f} mV | {lo:.0f} Hz – {hi / 1e3:.1f} kHz |"
          for a, g, v, lo, hi in ac_rows],
        "",
        "Dải 300–3000 Hz nằm trọn trong dải −3 dB ở mọi vị trí trimmer. Cận dưới do C2 với trở vào",
        "10 kΩ của MICIN; cận trên do điện cảm rò của T1 và tụ lọc RF C3.",
        "",
        "## Common mode: lọt nhiễu từ mát tàu sang mát Pi",
        "",
        "![Common mode](plots/common_mode.jpg)",
        "",
        "| Tần số | Lọt ra MICIN (dB re 1 V) | So với tín hiệu vi sai ở α = 1 |",
        "| --- | --- | --- |",
        *[f"| {fx / 1e3:g} kHz | {max(v, -150):.1f} dB | {max(v, -150) - gain_1k_max:.1f} dB |" for fx, v in cm_rows],
        "",
        "Giá trị dưới −150 dB ghi là −150 dB: thấp hơn mức này chỉ còn là sai số số học.",
        "",
        "Đường lọt duy nhất trong mô hình là điện dung giữa hai cuộn (50 pF, giả định). Ở tần số",
        "âm thanh, nhiễu 50 Hz giữa hai mát gần như không qua được biến áp.",
        "",
        "## Mức ra theo mức vào (1 kHz, α = 1, mức ra lớn nhất)",
        "",
        "![Transient](plots/transient_levels.jpg)",
        "",
        "Đường cong: t6, t7, t8, t9 ứng với 0,5; 1; 2,83; 6,3 Vrms vào (điện áp MICIN, gồm cả DC 1,75 V).",
        "",
        "| Mức vào (ngõ loa) | Ra trên MICIN (RMS) | Ra trên MICIN (đỉnh–đỉnh) | So với thang ADC 2,88 Vpp (0 dB) |",
        "| --- | --- | --- | --- |",
        *[f"| {vin:g} Vrms | {rms:.1f} mV | {pp:.1f} mV | {pct:.1f} % |" for vin, rms, pp, pct in tr_rows],
        "",
        "Ở vị trí trimmer khác, mức ra tỉ lệ thuận với α (mạch tuyến tính, xem bảng đáp tuyến).",
        "",
        "Thang 2,88 Vpp là ở độ lợi 0 dB. Bật mic boost (+12 hoặc +22 dB) hoặc tăng \"Mic Capture",
        "Volume\" làm thang này nhỏ đi tương ứng, nên mức ghi phải chỉnh lại trên phần cứng thật.",
        "",
        "## CM108B khởi động (VREF lên 1,75 V)",
        "",
        "![VREF power-up](plots/vref_power_up.jpg)",
        "",
        "Đường cong: t10 là MICIN, vr10 là VREF nội. ADC thấy hiệu MICIN − VREF.",
        "",
        f"Khi VREF lên, C2 nạp qua 10 kΩ của MICIN. Hiệu MICIN − VREF lớn nhất {1e3 * pop_peak:.0f} mV,",
        f"rồi giảm theo hằng số thời gian khoảng {1e3 * tau:.0f} ms (còn dưới 1 % sau khoảng {4.6e3 * tau:.0f} ms).",
        "Station chỉ mở luồng thu sau khi Pi đã nhận thiết bị USB, lâu hơn khoảng này nhiều, nên",
        "xung không vào bản ghi.",
        "",
        "## Đề xuất giá trị",
        "",
        f"Ngoài bộ chia áp, phần còn lại của mạch (R1, T1, R2, tải) có độ lợi khoảng {g_t:.2f} lần ở 1 kHz.",
        "Mức ra xấp xỉ:",
        "",
        "```",
        f"V_MICIN ≈ V_loa × {g_t:.2f} × (α × 1 kΩ) / (R3 + 1 kΩ)",
        "```",
        "",
        "Giữ R1 = 100 Ω, R3 = 22 kΩ, RV1 = 1 kΩ cho bản đầu. Sau khi đo theo mục 7 (mức loa thật",
        "và mức ghi thật qua CM108B trên board), chọn R3 sao cho mức loa lớn nhất thường dùng",
        "rơi vào khoảng giữa hành trình trimmer (α ≈ 0,5) và vẫn dưới thang ADC ở độ lợi đã chọn.",
        "",
        "## Giả định",
        "",
        "- Ngõ loa UM380 là nguồn áp, trở nội 0,5 Ω, thả nổi (có thể là BTL).",
        "- T1 theo datasheet SM-LP-5001: DCR 115 Ω mỗi cuộn, cảm kháng từ hoá 3,8 H, rò 6 mH,",
        "  tổn hao lõi 7,5 kΩ, tỉ số 1:1. Không mô hình bão hoà lõi.",
        "- Điện dung giữa hai cuộn 50 pF, chia đôi hai đầu. Datasheet không ghi; cần đo.",
        "- MICIN của CM108B theo datasheet: trở vào 10 kΩ, tự phân cực về VREF 1,75 V, thang ADC",
        "  2,88 Vpp ở 0 dB. Thời gian VREF lên (1 ms) là giả định.",
        "- Linh kiện lý tưởng, không có ký sinh của PCB.",
    ]
    (HERE / "RESULTS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"tip DC {v_tip:.2f} V; 1 kHz gain at alpha=1 {gain_1k_max:.1f} dB; "
          f"6.3 Vrms -> {tr_rows[-1][1]:.0f} mVrms; plots and RESULTS.md in {HERE}")


if __name__ == "__main__":
    main()
