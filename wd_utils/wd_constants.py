from . import wd_parameters as wd


# a dictionary mapping definitions to ID's of DC keeps
DC_KEEPS_DEFINITION_ID_DICT = {
    wd.KEEP_SPOT_A_LAT: 1.0,
    wd.KEEP_SPOT_A_LONG: 2.0,
    wd.KEEP_SPOT_A_RAD: 3.0,
    wd.KEEP_SPOT_A_TEMPF: 4.0,

    wd.KEEP_SPOT_B_LAT: 5.0,
    wd.KEEP_SPOT_B_LONG: 6.0,
    wd.KEEP_SPOT_B_RAD: 7.0,
    wd.KEEP_SPOT_B_TEMPF: 8.0,

    wd.KEEP_A: 9.0,
    wd.KEEP_E: 10.0,
    wd.KEEP_PERR: 11.0,
    wd.KEEP_F1: 12.0,
    wd.KEEP_F2: 13.0,
    wd.KEEP_PSHIFT: 14.0,
    wd.KEEP_VGA: 15.0,
    wd.KEEP_XINCL: 16.0,
    wd.KEEP_G1: 17.0,
    wd.KEEP_G2: 18.0,
    wd.KEEP_TAVC: 20.0,
    wd.KEEP_TAVH: 19.0,
    wd.KEEP_ALB1: 21.0,
    wd.KEEP_ALB2: 22.0,
    wd.KEEP_PHSV: 23.0,
    wd.KEEP_PCSV: 24.0,
    wd.KEEP_RM: 25.0,
    wd.KEEP_HJD0: 26.0,
    wd.KEEP_PZERO: 27.0,
    wd.KEEP_DPDT: 28.0,
    wd.KEEP_DPERDT: 29.0,
    wd.KEEP_A3B: 30.0,
    wd.KEEP_P3B: 31.0,
    wd.KEEP_XINCL3B: 32.0,
    wd.KEEP_E3B: 33.0,
    wd.KEEP_PERR3B: 34.,
    wd.KEEP_T03B: 35.0,
    wd.KEEP_DPCLOG: 41.0,
    wd.KEEP_DESEXTINC: 42.0,

    wd.KEEP_SPOT_A_TSTART: 43.0,
    wd.KEEP_SPOT_A_TMAX1: 44.0,
    wd.KEEP_SPOT_A_TMAX2: 45.0,
    wd.KEEP_SPOT_A_TEND: 46.0,

    wd.KEEP_SPOT_B_TSTART: 47.0,
    wd.KEEP_SPOT_B_TMAX1: 48.0,
    wd.KEEP_SPOT_B_TMAX2: 49.0,
    wd.KEEP_SPOT_B_TEND: 50.0,

    wd.KEEP_HLA: 56.0,
    wd.KEEP_CLA: 57.0,
    wd.KEEP_X1A: 58.0,
    wd.KEEP_X2A: 59.0,
    wd.KEEP_EL3A: 60.0
}

# reverse of the dictionary above
DC_KEEPS_ID_DEFINITION_DICT = {value: key for key, value in list(DC_KEEPS_DEFINITION_ID_DICT.items())}

# dictionaries below map DC keeps to the parameters they adjust.
# these are found in the main DC container
DC_KEEPS_SYSTEM_DICT = {
    wd.KEEP_A: wd.A,
    wd.KEEP_E: wd.E,
    wd.KEEP_PERR: wd.PERR,
    wd.KEEP_F1: wd.F1,
    wd.KEEP_F2: wd.F2,
    wd.KEEP_PSHIFT: wd.PSHIFT,
    wd.KEEP_VGA: wd.VGA,
    wd.KEEP_XINCL: wd.XINCL,
    wd.KEEP_G1: wd.GR1,
    wd.KEEP_G2: wd.GR2,
    wd.KEEP_TAVH: wd.TAVH,
    wd.KEEP_TAVC: wd.TAVC,
    wd.KEEP_ALB1: wd.ALB1,
    wd.KEEP_ALB2: wd.ALB2,
    wd.KEEP_PHSV: wd.PHSV,
    wd.KEEP_PCSV: wd.PCSV,
    wd.KEEP_RM: wd.RM,
    wd.KEEP_HJD0: wd.HJD0,
    wd.KEEP_PZERO: wd.PZERO,
    wd.KEEP_DPDT: wd.DPDT,
    wd.KEEP_DPERDT: wd.DPERDT_DC,
    wd.KEEP_A3B: wd.A3B,
    wd.KEEP_P3B: wd.P3B,
    wd.KEEP_XINCL3B: wd.XINCL3B,
    wd.KEEP_E3B: wd.E3B,
    wd.KEEP_PERR3B: wd.PERR3B,
    wd.KEEP_T03B: wd.TC3B,
    wd.KEEP_DPCLOG: wd.DPCLOG_DC,
    wd.KEEP_DESEXTINC: wd.DESEXTINC
}

# these are found in the spot selected with KSPA and NSPA
DC_KEEPS_SPOT_A_DICT = {
    wd.KEEP_SPOT_A_LAT: wd.XLAT,
    wd.KEEP_SPOT_A_LONG: wd.XLONG,
    wd.KEEP_SPOT_A_RAD: wd.RADSP,
    wd.KEEP_SPOT_A_TEMPF: wd.TEMSP,
    wd.KEEP_SPOT_A_TSTART: wd.TSTART,
    wd.KEEP_SPOT_A_TMAX1: wd.TMAX1,
    wd.KEEP_SPOT_A_TMAX2: wd.TMAX2,
    wd.KEEP_SPOT_A_TEND: wd.TFINAL
}

# these are found in the spot selected with KSPB and NSPB
DC_KEEPS_SPOT_B_DICT = {
    wd.KEEP_SPOT_B_LAT: wd.XLAT,
    wd.KEEP_SPOT_B_LONG: wd.XLONG,
    wd.KEEP_SPOT_B_RAD: wd.RADSP,
    wd.KEEP_SPOT_B_TEMPF: wd.TEMSP,
    wd.KEEP_SPOT_B_TSTART: wd.TSTART,
    wd.KEEP_SPOT_B_TMAX1: wd.TMAX1,
    wd.KEEP_SPOT_B_TMAX2: wd.TMAX2,
    wd.KEEP_SPOT_B_TEND: wd.TFINAL
}

# these are found in each light curve
DC_KEEPS_LIGHT_CURVE_DICT = {
    wd.KEEP_HLA: wd.HLA_DC,
    wd.KEEP_CLA: wd.CLA_DC,
    wd.KEEP_X1A: wd.X1A,
    wd.KEEP_X2A: wd.X2A,
    wd.KEEP_EL3A: wd.EL3A
}
