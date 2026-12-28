import os
import sys

# make wd_utils importable when running this file from the examples folder
EXAMPLES_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(EXAMPLES_DIR))

from wd_utils import wd_parameters as wd
from wd_utils import wd_io, wd_constants, wd_containers
import numpy

"""
An example file for using DC functions of wd_utils.
The parameters below are a starting point and quick reference:
copy this file and change the values for your own solution.
"""

dc_params = wd_containers.DCParameterContainer()

# general params
dc_params[wd.JDPHS] = 2
dc_params[wd.IFCGS] = 0
dc_params[wd.MODE] = 5
dc_params[wd.ICOR1] = 0
dc_params[wd.ICOR2] = 0

# system params
dc_params[wd.HJD0] = 54954.534784
dc_params[wd.PZERO] = 1.655473
dc_params[wd.DPDT] = 0
dc_params[wd.PSHIFT] = 0.0015983790
dc_params[wd.DELPH] = 0
dc_params[wd.NGA] = 1
dc_params[wd.E] = 0
dc_params[wd.A] = 7.51
dc_params[wd.F1] = 1
dc_params[wd.F2] = 1
dc_params[wd.VGA] = -16.2446
dc_params[wd.XINCL] = 70.966
dc_params[wd.TAVH] = 7000
dc_params[wd.TAVC] = 4293
dc_params[wd.PHSV] = 4.9582
dc_params[wd.PCSV] = 2.2574
dc_params[wd.RM] = 0.21
dc_params[wd.PERR] = 1.570796327
dc_params[wd.DPERDT_DC] = 0
dc_params[wd.THE] = 0
dc_params[wd.VUNIT_DC] = 1
dc_params[wd.ABUNIN] = 0
dc_params[wd.DPCLOG_DC] = 1.83714

# surface params
dc_params[wd.IFAT1] = 1
dc_params[wd.IFAT2] = 1
dc_params[wd.GR1] = 0.320
dc_params[wd.GR2] = 0.270
dc_params[wd.IPB] = 0
dc_params[wd.MREF] = 1
dc_params[wd.NREF] = 1
dc_params[wd.N1] = 30
dc_params[wd.N2] = 30
dc_params[wd.ALB1] = 0.5
dc_params[wd.ALB2] = 0.699
dc_params[wd.LD1] = 1
dc_params[wd.LD2] = 1
dc_params[wd.XBOL1] = 0.471
dc_params[wd.XBOL2] = 0.531
dc_params[wd.YBOL1] = 0
dc_params[wd.YBOL2] = 0

# third body
dc_params[wd.IF3B] = 0
dc_params[wd.A3B] = 0
dc_params[wd.P3B] = 0
dc_params[wd.XINCL3B] = 0
dc_params[wd.E3B] = 0
dc_params[wd.PERR3B] = 0
dc_params[wd.TC3B] = 0

# general dc params
dc_params[wd.ISYM] = 1
dc_params[wd.MAGLITE] = 0
dc_params[wd.LINKEXT] = 0
dc_params[wd.DESEXTINC] = 0
dc_params[wd.N1L] = 30
dc_params[wd.N2L] = 30

# spot params
dc_params[wd.NOMAX] = 0
dc_params[wd.KSPEV] = 0
dc_params[wd.KSPOT] = 2  # 2 uses vector fractional area algorithm (wilson 2012b)
dc_params[wd.FSPOT1] = 1
dc_params[wd.FSPOT2] = 1
dc_params[wd.IFSMV1] = 0
dc_params[wd.IFSMV2] = 0

# which spots to fit?
dc_params[wd.KSPA] = 1
dc_params[wd.NSPA] = 1
dc_params[wd.KSPB] = 0
dc_params[wd.NSPB] = 0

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
dc_params.keeps[wd.KEEP_XINCL] = 0
dc_params.keeps[wd.KEEP_PSHIFT] = 0
dc_params.keeps[wd.KEEP_TAVC] = 0
dc_params.keeps[wd.KEEP_HLA] = 0
dc_params.keeps[wd.KEEP_PHSV] = 0

# create WDIO object with parameter container and relevant paths
dcio = wd_io.DCIO(dc_params, wd_path="/home/varnani/WD",
                             dc_binary_name="dc_precompiled_linux")

# run 3 iterations, each one continues from the previous solution
for i in range(3):
    # fill input for solution
    dcio.fill_for_solution()

    # save the input
    dcio.save()

    # call the wd binary
    dcio.run()

    # write the output values back into dc_params
    dcio.update_from_results()

    # also, these functions can be chained like so:
    # dcio.fill_for_solution().save().run().update_from_results()

# read solution results of the last iteration
results = dcio.read_results()

# print results. check read_results() source code for output shape information
print("Solution results:\n-----------")
for result in results:
    output = " " + wd_constants.DC_KEEPS_ID_DEFINITION_DICT[result[0]].name + ":\n" \
             "  Input: " + str(result[2]) + "\n" \
             "  Correction: " + str(result[3]) + "\n" \
             "  Output: " + str(result[4])

    if result[1] != 0.0:
        output = output + "\n  (for curve #" + str(int(result[1])) + ")"

    print(output)
