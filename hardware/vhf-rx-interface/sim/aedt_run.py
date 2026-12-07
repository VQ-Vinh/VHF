# Runs inside Ansys Electronics Desktop (ansysedtsv -ng -runscriptandexit), started by run_sim.py.
# The Student build has no netlist-only design type, so the netlist goes into a Circuit design as
# a netlist data block. The analyses are AEDT setups (not .ac/.tran lines), so AEDT's own
# reporter can plot them; the plots are exported as images next to this script.
import os
import traceback

netlist = os.environ["SIM_NETLIST"]
build = os.environ["SIM_BUILD"]
plots = os.environ["SIM_PLOTS"]
log = open(os.path.join(build, "aedt_run.log"), "w")

COMMON = ["OptionName:=", "(Default Options)", "AdditionalOptions:=", "", "AlterBlockName:=", "",
          "FilterText:=", "", "AnalysisEnabled:=", 1, ["NAME:OutputQuantities"], ["NAME:NoiseOutputQuantities"]]
CTX_LNA = ["NAME:Context", "SimValueContext:=", [3, 0, 2, 0, False, False, -1, 1, 0, 1, 1, "", 0, 0]]
CTX_TRAN = ["NAME:Context", "SimValueContext:=", [1, 0, 2, 0, False, False, -1, 1, 0, 1, 1, "", 0, 0]]
REPORTS = [
    # name, solution, context, sweep variable, x, traces
    ("AC differential", "LNA1", CTX_LNA, "F", "F", ["dB(V(t1))", "dB(V(t2))", "dB(V(t3))", "dB(V(t4))"]),
    ("Common mode", "LNA1", CTX_LNA, "F", "F", ["dB(V(t5))"]),
    ("Transient levels", "Tran1", CTX_TRAN, "Time", "Time", ["V(t6)", "V(t7)", "V(t8)", "V(t9)"]),
    ("VREF power-up", "Tran1", CTX_TRAN, "Time", "Time", ["V(t10)", "V(vr10)"]),
]

try:
    project = oDesktop.NewProject()  # noqa: F821 - injected by AEDT
    project.InsertDesign("Circuit Design", "vhf_rx", "", "")
    design = project.SetActiveDesign("vhf_rx")
    design.GetModule("DataBlock").AddNetlistDataBlock(
        ["NAME:DataBlock", "name:=", "board", "filename:=", netlist, "filelocation:=", 0])
    sim = design.GetModule("SimSetup")
    sim.AddDCAnalysis(["NAME:SimSetup", "DataBlockID:=", 15] + COMMON + ["Name:=", "DC1"])
    sim.AddLinearNetworkAnalysis(
        ["NAME:SimSetup", "DataBlockID:=", 16] + COMMON +
        ["Name:=", "LNA1", "LinearFrequencyData:=", [False, 0.1, False, "", False],
         ["NAME:SweepDefinition", "Variable:=", "F", "Data:=", "DEC 10Hz 1MHz 50",
          "OffsetF1:=", False, "Synchronize:=", 0]])
    sim.AddTransient(
        ["NAME:SimSetup", "DataBlockID:=", 10] + COMMON +
        ["Name:=", "Tran1", "TransientData:=", ["5us", "30ms"],
         "TransientNoiseData:=", [False, "", "", 0, 1, 0, False, 1], "TransientOtherData:=", ["default"]])
    project.SaveAs(os.path.join(build, "vhf_rx.aedt"), True)
    for setup in ("DC1", "LNA1", "Tran1"):
        design.Analyze(setup)
        log.write("RESULTS %s %s\n" % (setup, design.GetResultsDirectory(setup, "", True)))

    rep = design.GetModule("ReportSetup")
    for name, sol, ctx, var, x, traces in REPORTS:
        rep.CreateReport(name, "Standard", "Rectangular Plot", sol, ctx, [var + ":=", ["All"]],
                         ["X Component:=", x, "Y Component:=", traces])
        if var == "F":  # frequency reports read better on a log axis
            rep.ChangeProperty(["NAME:AllTabs", ["NAME:Scaling", ["NAME:PropServers", name + ":AxisX"],
                                ["NAME:ChangedProps", ["NAME:Axis Scaling", "Value:=", "Log"]]]])
        image = os.path.join(plots, name.lower().replace(" ", "_").replace("-", "_") + ".jpg")
        rep.ExportImageToFile(name, image, 1400, 800)
        log.write("IMAGE %s\n" % image)
    project.Save()
except Exception:
    log.write("ERROR " + traceback.format_exc())
log.close()
