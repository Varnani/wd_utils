import os
import sys

# make wd_utils importable when running this file from the examples folder
EXAMPLES_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(EXAMPLES_DIR))

from wd_utils import wd_io, wd_constants, wd_containers
import numpy

"""
An example file for using DC functions of wd_utils.
The parameters below are a starting point and quick reference:
copy this file and change the values for your own solution.
"""

dc_params = wd_containers.DCParameterContainer()

# general params
dc_params["jdphs"] = 2
dc_params["ifcgs"] = 0
dc_params["mode"] = 5
dc_params["icor1"] = 0
dc_params["icor2"] = 0

# system params
dc_params["hjd0"] = 54954.534784
dc_params["pzero"] = 1.655473
dc_params["dpdt"] = 0
dc_params["pshift"] = 0.0015983790
dc_params["delph"] = 0
dc_params["nga"] = 1
dc_params["e"] = 0
dc_params["a"] = 7.51
dc_params["f1"] = 1
dc_params["f2"] = 1
dc_params["vga"] = -16.2446
dc_params["xincl"] = 70.966
dc_params["tavh"] = 7000
dc_params["tavc"] = 4293
dc_params["phsv"] = 4.9582
dc_params["pcsv"] = 2.2574
dc_params["rm"] = 0.21
dc_params["perr"] = 1.570796327
dc_params["dperdt"] = 0
dc_params["the"] = 0
dc_params["vunit"] = 1
dc_params["abunin"] = 0
dc_params["dpclog"] = 1.83714

# surface params
dc_params["ifat1"] = 1
dc_params["ifat2"] = 1
dc_params["gr1"] = 0.320
dc_params["gr2"] = 0.270
dc_params["ipb"] = 0
dc_params["mref"] = 1
dc_params["nref"] = 1
dc_params["n1"] = 30
dc_params["n2"] = 30
dc_params["alb1"] = 0.5
dc_params["alb2"] = 0.699
dc_params["ld1"] = 1
dc_params["ld2"] = 1
dc_params["xbol1"] = 0.471
dc_params["xbol2"] = 0.531
dc_params["ybol1"] = 0
dc_params["ybol2"] = 0

# third body
dc_params["if3b"] = 0
dc_params["a3b"] = 0
dc_params["p3b"] = 0
dc_params["xincl3b"] = 0
dc_params["e3b"] = 0
dc_params["perr3b"] = 0
dc_params["tc3b"] = 0

# general dc params
dc_params["isym"] = 1
dc_params["maglite"] = 0
dc_params["linkext"] = 0
dc_params["desextinc"] = 0
dc_params["n1l"] = 30
dc_params["n2l"] = 30

# spot params
dc_params["nomax"] = 0
dc_params["kspev"] = 0
dc_params["kspot"] = 2  # 2 uses vector fractional area algorithm (wilson 2012b)
dc_params["fspot1"] = 1
dc_params["fspot2"] = 1
dc_params["ifsmv1"] = 0
dc_params["ifsmv2"] = 0

# which spots to fit?
dc_params["kspa"] = 1
dc_params["nspa"] = 1
dc_params["kspb"] = 0
dc_params["nspb"] = 0

# params that can remain in their default values
# dc_params["ko"]
# dc_params["kdisk"]
# dc_params["ifder"]
# dc_params["iflcin"]
# dc_params["ifoc"]

# params that should not be modified, utility handles these itself
# dc_params["ifvc1"]
# dc_params["ifvc2"]
# dc_params["nlc"]
# dc_params["iftime"]
# dc_params["nppl"]

# add spots
dc_params.add_spot(1, 1.71127, 1.61975, 0.22156, 1.02222, 50800, 50900, 50930, 51100)

# add observations
lc = numpy.loadtxt(os.path.join(EXAMPLES_DIR, "kic7385478_phase_intensity.dat"), unpack=True)
vr1 = numpy.loadtxt(os.path.join(EXAMPLES_DIR, "kic7385478_vr1.dat"), unpack=True)
vr2 = numpy.loadtxt(os.path.join(EXAMPLES_DIR, "kic7385478_vr2.dat"), unpack=True)

# light curve
dc_params.add_light_curve(26, 10.732025, 1, 0.462, 0.344, 0, 0, 0, 0.000178, 1, 0, 0, 0, 0,
                          lc[0], lc[1], lc[2], wla=0.592,
                          xunit=1.0, spha1=0.05, spha2=0.45, spha3=0.55, spha4=0.95)

# velocity curves
dc_params.add_velocity_curve(1, 9, 1, 0.592, vr1[0], vr1[1], vr1[2])
dc_params.add_velocity_curve(2, 25, 1, 0.592, vr2[0], vr2[1], vr2[2])

# adjust keeps
dc_params.keeps["xincl"] = 0
dc_params.keeps["pshift"] = 0
dc_params.keeps["tavc"] = 0
dc_params.keeps["hla"] = 0
dc_params.keeps["phsv"] = 0

# create WDIO object with parameter container and relevant paths
dcio = wd_io.DCIO(dc_params, wd_path="/home/varnani/WD",
                             dc_binary_name="dc_precompiled_linux")

# fill input for solution
dcio.fill_for_solution()

# save the input
dcio.save()

# call the wd binary
dcio.run()

# read solution results
results = dcio.read_results()

# also, these functions can be chained like so:
# results = dcio.fill_for_solution().save().run().read_results()

# print results. check read_results() source code for output shape information
print("Solution results:\n-----------")
for result in results:
    output = " " + wd_constants.DC_KEEPS_ID_NAME_DICT[result[0]] + ":\n" \
             "  Input: " + str(result[2]) + "\n" \
             "  Correction: " + str(result[3]) + "\n" \
             "  Output: " + str(result[4])

    if result[1] != 0.0:
        output = output + "\n  (for curve #" + str(int(result[1])) + ")"

    print(output)
