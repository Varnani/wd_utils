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
