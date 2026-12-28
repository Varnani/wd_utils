import os
import sys

# make wd_utils importable when running this file from the examples folder
EXAMPLES_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(EXAMPLES_DIR))

from wd_utils import wd_parameters as wd
from wd_utils import wd_io, wd_containers
from matplotlib import pyplot

"""
An example file for using LC functions of wd_utils.
The parameters below are a starting point and quick reference:
copy this file and change the values for your own solution.
"""

lc_params = wd_containers.LCParameterContainer()

# general params
lc_params[wd.JDPHS] = 2
lc_params[wd.IFCGS] = 0
lc_params[wd.MODE] = 5
lc_params[wd.ICOR1] = 0
lc_params[wd.ICOR2] = 0

# system params
lc_params[wd.HJD0] = 54954.534784
lc_params[wd.PZERO] = 1.655473
lc_params[wd.DPDT] = 0
lc_params[wd.PSHIFT] = 0.0015983790
lc_params[wd.DELPH] = 0
lc_params[wd.NGA] = 1
lc_params[wd.E] = 0
lc_params[wd.A] = 7.51
lc_params[wd.F1] = 1
lc_params[wd.F2] = 1
lc_params[wd.VGA] = -16.2446
lc_params[wd.XINCL] = 70.966
lc_params[wd.TAVH] = 7000
lc_params[wd.TAVC] = 4293
lc_params[wd.PHSV] = 4.9582
lc_params[wd.PCSV] = 2.2574
lc_params[wd.RM] = 0.21
lc_params[wd.PERR] = 1.570796327
lc_params[wd.DPERDT_LC] = 0
lc_params[wd.THE] = 0
lc_params[wd.VUNIT_LC] = 1
lc_params[wd.ABUNIN] = 0
lc_params[wd.DPCLOG_LC] = 1.83714

# surface params
lc_params[wd.IFAT1] = 1
lc_params[wd.IFAT2] = 1
lc_params[wd.GR1] = 0.320
lc_params[wd.GR2] = 0.270
lc_params[wd.IPB] = 0
lc_params[wd.MREF] = 1
lc_params[wd.NREF] = 1
lc_params[wd.N1] = 30
lc_params[wd.N2] = 30
lc_params[wd.ALB1] = 0.5
lc_params[wd.ALB2] = 0.699
lc_params[wd.LD1] = 1
lc_params[wd.LD2] = 1
lc_params[wd.XBOL1] = 0.471
lc_params[wd.XBOL2] = 0.531
lc_params[wd.YBOL1] = 0
lc_params[wd.YBOL2] = 0

# third body
lc_params[wd.IF3B] = 0
lc_params[wd.A3B] = 0
lc_params[wd.P3B] = 0
lc_params[wd.XINCL3B] = 0
lc_params[wd.E3B] = 0
lc_params[wd.PERR3B] = 0
lc_params[wd.TC3B] = 0

# spot params
lc_params[wd.NOMAX] = 0
lc_params[wd.KSPEV] = 0
lc_params[wd.KSPOT] = 1
lc_params[wd.FSPOT1] = 1
lc_params[wd.FSPOT2] = 1
lc_params[wd.IFSMV1] = 0
lc_params[wd.IFSMV2] = 0

# noise
lc_params[wd.STDEV] = 0.0
lc_params[wd.NOISE] = 0.0
lc_params[wd.SEED] = 138472375

# steps
lc_params[wd.HJDST] = 50000
lc_params[wd.HJDSP] = 51000
lc_params[wd.HJDIN] = lc_params[wd.PZERO].get() / 100.0
lc_params[wd.PHSTRT] = 0
lc_params[wd.PHSTOP] = 1
lc_params[wd.PHIN] = 0.001

# normalization
lc_params[wd.PHN] = 0.25

# temperature estimation params
lc_params[wd.PHOBS] = 0.25
lc_params[wd.LSP] = 1
lc_params[wd.TOBS] = 7000

# line profile parameters
lc_params[wd.BINWM1] = 0.00001
lc_params[wd.SC1] = 1.0
lc_params[wd.SL1] = 0.0
lc_params[wd.NF1] = 1

lc_params[wd.BINWM2] = 0.00001
lc_params[wd.SC2] = 1.0
lc_params[wd.SL2] = 0.0
lc_params[wd.NF2] = 1

# add spot
lc_params.add_spot(1, 1.71127, 1.61975, 0.22156, 1.02222, 50800, 50900, 50930, 51100)

# set synthetic curve
lc_params.set_synthetic_curve(26, 10.5, 1, 0.5, 0.5, 0, 0, 0, 0, 8, 1, 0.592, 0, 0)

# add spectral lines
lc_params.add_spectral_line(2, 0.55, 0.00001, 0.5, 0)

# create WDIO object with parameter container and relevant paths
lcio = wd_io.LCIO(lc_params, wd_path="/home/varnani/WD",
                             lc_binary_name="lc_precompiled_linux")

# fill input for synthetic light curve
lcio.fill_for_synthetic_light_curve()

# save the input
lcio.save()

# call the WD binary
lcio.run()

# read the results for synthetic light curve
results = lcio.read_synthetic_light_curve()

# also, these functions can be chained like so:
# results = lcio.fill_for_synthetic_light_curve().save().run().read_synthetic_light_curve()

# plot results
pyplot.plot(results[1], results[4], "ko", markersize=2)
pyplot.show()
