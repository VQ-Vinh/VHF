* PRANA VHF RX interface board v0.2 (E2, CM108B on board) - Nexxim (HSPICE-compatible) netlist, loaded as an AEDT
* netlist data block (no .end: AEDT appends this text to its own top-level netlist)
* Same topology as vhf-rx-interface.kicad_sch. Node 0 is the board's Pi-side ground (USB ground).
* Values marked "assumption" are not from a datasheet; see RESULTS.md.

* Board: J1 -> R1/C1 -> T1 (Bourns SM-LP-5001) -> R2, R3 + RV1 divider -> C2 -> C3 -> CM108B MICIN (node tip)
* alpha = RV1 wiper position, 0 = GND end, 1 = R3 end
.subckt iface accp accn tip alpha=0.5
R1 accp prip 100
C1 prip accn 1n
* T1 from the SM-LP-5001 datasheet: DCR 115 ohm per winding, 3.8 H shunt inductance,
* 6 mH leakage (k = sqrt(1 - 6m/3.8)), 7.5 kohm shunt (core) loss, 1:1 turns
Rp prip pa 115
Lp pa accn 3.8
Rcore pa accn 7500
Ls sx 0 3.8
K1 Lp Ls 0.99921
Rs sechi sx 115
* Interwinding capacitance 50 pF split over both winding ends (assumption, not in datasheet)
Cw1 pa sx 25p
Cw2 accn 0 25p
R2 sechi 0 620
R3 sechi divtop 22k
Rva divtop wiper 'max(1000*(1-alpha), 1m)'
Rvb wiper 0 'max(1000*alpha, 1m)'
C2 wiper tip 1u
C3 tip 0 1n
.ends

* CM108B MICIN [CM108B datasheet]: 10 kohm input, self-biased to the internal VREF (1.75 V).
* No mic bias and no coupling capacitor inside the path: C2 on the board is the only DC block.
.subckt micin tip
Vr vr 0 1.75
Rin tip vr 10k
.ends

* ---- AC, differential: 1 V across the speaker output (0.5 ohm source), primary floating
Vd1 s1 n1 AC 1
Rg1 s1 p1 0.5
Rf1 n1 0 1meg
X1 p1 n1 t1 iface alpha=0.05
XM1 t1 micin

Vd2 s2 n2 AC 1
Rg2 s2 p2 0.5
Rf2 n2 0 1meg
X2 p2 n2 t2 iface alpha=0.25
XM2 t2 micin

Vd3 s3 n3 AC 1
Rg3 s3 p3 0.5
Rf3 n3 0 1meg
X3 p3 n3 t3 iface alpha=0.5
XM3 t3 micin

Vd4 s4 n4 AC 1
Rg4 s4 p4 0.5
Rf4 n4 0 1meg
X4 p4 n4 t4 iface alpha=1
XM4 t4 micin

* ---- AC, common mode: 1 V between ship ground and Pi ground, no speaker signal, alpha = 1
Vcm ship 0 AC 1
Rgc ship pc 0.5
X5 pc ship t5 iface alpha=1
XM5 t5 micin

* ---- Transient: 1 kHz at 0.5 / 1 / 2.83 (2 W into 4 ohm) / 6.3 Vrms (10 W into 4 ohm), alpha = 1
Vt6 s6 n6 SIN(0 0.7071 1k)
Rg6 s6 p6 0.5
Rf6 n6 0 1meg
X6 p6 n6 t6 iface alpha=1
XM6 t6 micin

Vt7 s7 n7 SIN(0 1.4142 1k)
Rg7 s7 p7 0.5
Rf7 n7 0 1meg
X7 p7 n7 t7 iface alpha=1
XM7 t7 micin

Vt8 s8 n8 SIN(0 4.0022 1k)
Rg8 s8 p8 0.5
Rf8 n8 0 1meg
X8 p8 n8 t8 iface alpha=1
XM8 t8 micin

Vt9 s9 n9 SIN(0 8.9095 1k)
Rg9 s9 p9 0.5
Rf9 n9 0 1meg
X9 p9 n9 t9 iface alpha=1
XM9 t9 micin

* ---- Transient: codec power-up at 5 ms, VREF ramps 0 -> 1.75 V in 1 ms (ramp time: assumption), no signal,
* alpha = 0.5. The ADC sees MICIN relative to VREF: V(t10) - V(vr10)
X10 p10 n10 t10 iface alpha=0.5
Rs10 p10 n10 0.5
Rf10 n10 0 1meg
Vr10 vr10 0 PWL(0 0 5m 0 6m 1.75)
Rin10 t10 vr10 10k
