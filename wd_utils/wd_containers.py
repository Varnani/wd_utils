from . import wd_parameters as wd
import math


class Parameter:
    def __init__(self, definition, value=None):
        self.definition = definition
        self.set(value)

    def set(self, value):
        self._value = value

    def get(self):
        return self._value

    def format(self):

        """format the value for wd input, strictly fitting it into the field_width characters.
        this is the core of what this utility does.

        wd reads its input with fixed width FORMAT statements, like F15.6 or
        D13.6. the definition supplies the format specifier: width 15, precision 6 and code "F"
        correspond to an input wd labels as F15.6.

        a primer on how fortran reads an input field into a real (double precision float) value:
            - let's assume that for F15.6,
                F is ftype,
                15 is fwidth,
                6 is d.
            - F, D and E are possible ftype values. they behave the same
            on input. no change whatsoever. they matter more on output (out of scope here).
            - fortran reads exactly fwidth characters first. that width is the real
            contract between writer and reader, much like a punchcard.
            in addition, this means that no whitespace is needed between values.
            this is especially problematic when reading output fields (out of scope here).
            - if the written input has a decimal point, d is ignored,
            so more digits after the dot than what d specifies is fine.
            - if there is no decimal point in the written input, the last
            d digits become the fraction: "1" in a F15.6 field will
            be read as 0.000001. this behaviour is often called "implied decimal point rule".
            - the written exponent letter must be either D or E ("5.0D-05"). F is not valid
            there, even if the ftype is F.

        algorithm for floats:
            - format_type is the descriptor letter of the format specifier.
            it only picks the exponent letter, and any value is converted
            to a valid one (D or E). it has no other use here.
            - requested_precision is treated as an upper limit hint for max precision
            and it may not be possible to fulfill it.
            - values with magnitude equal to or larger than 1 use fixed point formatting
            (f python format) and requested_precision means decimals in this case.
            the integer part is never shortened, so values like HJDs are never damaged.
            - other values (between 1 and -1) use requested_precision as
            significant digits instead and use general notation (g python format)
            so small values such as 0.0000123 are not rounded to 0.000.
            below 1e-4 this produces exponent form like "1.23D-5".
            - if the text doesn't fit, "0." is first shortened to "."
            ("-.0050044" is valid input for fortran). if it still doesn't fit,
            it is re-formatted with one less digit of precision (one less decimal for fixed,
            one less significant digit for general format), rounding from the
            original value each time. the integer part is never shortened.
            - nan and inf raise ValueError (not valid inputs for wd anyway).
            - because of the "implied decimal point rule", we always write a decimal point
            or at least a dot if we can't fit the "0" to make our inputs unambiguous.
            the reason we put a "0" anyway even when it is not needed is readability.
            - a known limitation: large values have no exponent fallback. the integer part is never
            shortened and is followed by at least ".". this means a value whose integer part
            has more than field_width - 1 digits (field_width - 2 if negative) raises ValueError
            since it cannot fit, e.g. width 11 fits up to:
                        9999999999.
                        -999999999.
            fortran would accept "2.5D9" here, but that is not implemented to keep this simple.
            the only realistic case is observation weights (8 wide, raises at about 1e7),
            e.g. when using 1/sigma^2. scale all weights down by the same factor then.

        algorithm for integers:
            - written as str(int(value)), right-aligned.
            - format_type and requested_precision are ignored.
            - signed=True adds "+" to positive values.
            - non-whole floats raise ValueError, whole ones are accepted (2.0 -> 2).
        """

        definition = self.definition
        field_width = definition.width
        requested_precision = definition.precision
        format_type = definition.code
        signed = definition.signed
        if field_width is None:
            raise ValueError("No direct input format for " + definition.name)

        if self._value is None:
            raise ValueError("Can't format value, it is None:" +
                                "\nName      : " + self.definition.name +
                                "\nInput     : " + repr(self._value))

        if not math.isfinite(self._value):
            raise ValueError("Can't format value, not finite:" +
                                "\nName      : " + self.definition.name +
                                "\nInput     : " + repr(self._value))

        output = ""

        if self.definition.value_type == float:
            exp_letter = format_type if format_type in ("D", "d", "E", "e") else "D"

            if self._value == 0.0 and field_width < 3:
                return "0.0"[:field_width].rjust(field_width) # try to cram 0.0

            # use fewer digits until the text fits the field
            for current_precision in range(requested_precision, -1, -1):
                if 1.0 > self._value > -1.0: # using g format for values between -1 and 1
                    output = "{:.{precision}g}".format(self._value, precision=max(current_precision, 1))
                else:
                    output = "{:.{precision}f}".format(self._value, precision=current_precision)

                mantissa, separator, exponent = output.partition("e")
                if separator:
                    exponent = str(int(exponent)) # "-05" to "-5", leaves room for one more digit
                if "." not in mantissa:
                    mantissa = mantissa + "." # avoid "implied decimal point rule" in fortran
                else:
                    mantissa = mantissa.rstrip("0") # strip unnecessary 0s
                if mantissa.endswith(".") and len(mantissa + separator + exponent) < field_width:
                    mantissa = mantissa + "0" # we can fit a "0"
                if len(mantissa + separator + exponent) > field_width and mantissa.lstrip("-").startswith("0."):
                    mantissa = mantissa.replace("0.", ".", 1)   # '-.005' is valid in fortran
                output = mantissa + (exp_letter + exponent if separator else "")
                if len(output) <= field_width:
                    return " " * (field_width - len(output)) + output

            raise ValueError("Can't format float, can't fit within the requested format specifier:" +
                             "\nName      : " + self.definition.name +
                             "\nWidth     : " + str(field_width) +
                             "\nPrecision : " + str(requested_precision) +
                             "\nInput     : " + repr(self._value))

        elif self.definition.value_type == int:
            int_val = int(self._value)

            if int_val != self._value:
                raise ValueError("Can't format integer, value is not a whole number:" +
                                 "\nName   : " + self.definition.name +
                                 "\nInput  : " + repr(self._value))

            str_val = str(int_val)

            if signed and int_val > 0:
                str_val = "+" + str_val

            output = (" " * (field_width - len(str_val))) + str_val

            if len(output) > field_width:
                raise ValueError("Can't format integer, can't fit within the requested format specifier:" +
                                 "\nName   : " + self.definition.name +
                                 "\nWidth  : " + str(field_width) +
                                 "\nInput  : " + repr(self._value) +
                                 "\nOutput : " + output)

            else:
                return output

        else:
            raise TypeError("Can't format value, target type must be either float or integer:" +
                             "\nName   : " + self.definition.name +
                             "\nType   : " + repr(self.definition.value_type))

    def __repr__(self):
        return "Parameter({0}, {1}, value={2})".format(self.definition.name, self.definition.value_type, self.get())

    def __str__(self):
        return "Parameter {0}: {1}, {2}".format(self.definition.name, self.get(), self.definition.value_type)


class _ParameterContainer:
    def __init__(self, name):
        self.name = name
        self.data = []

        self._parameter_dict = {}

    def _add_parameter(self, definition, value=None):
        if definition in self._parameter_dict:
            raise KeyError(str(definition) + " already exists.")
        self._parameter_dict[definition] = Parameter(definition, value)

    def _add_data(self, *columns):
        self.data = list(columns)

    def check_values(self):
        none_list = []
        for parameter in self:
            if parameter.get() is None:
                none_list.append(parameter)

        if len(none_list) > 0:
            output = "    "
            i = 0
            for parameter in none_list:
                output = output + parameter.definition.name + ", "
                i = i + 1
                if i >= 5:
                    output = output + "\n    "
                    i = 0
            raise ValueError("Following parameters are not filled:\n" + output)

        else:
            return True

    def __getitem__(self, definition):
        return self._parameter_dict[definition]

    def __setitem__(self, definition, value):
        if definition not in self._parameter_dict:
            raise ValueError(str(definition) + " does not exist.")
        self._parameter_dict[definition].set(value)

    def __iter__(self):
        for parameter in list(self._parameter_dict.values()):
            yield parameter

    def __repr__(self):
        return "<ParameterContainer for " + self.name + \
               ", parameters: " + str(len(list(self._parameter_dict.keys()))) + \
               ", data: " + str(len(self.data)) + " columns>"

    def __str__(self):
        output = "ParameterContainer " + self.name + ":\n"
        i = 0
        for parameter in self:
            output = output + parameter.definition.name + ": " + str(parameter.get()) + ", "
            if i == 8:
                output = output + "\n"
                i = 0
            i = i + 1

        output = output + "\n"

        if len(self.data) != 0:
            output = output + "\nAvailable data: " + str(len(self.data)) + " columns"
        return output


class _CommonParameterContainer(_ParameterContainer):

    def __init__(self, name="Common"):
        _ParameterContainer.__init__(self, name)
        self._populate_general_parameters()
        self.star1_spots = []
        self.star2_spots = []

    def _populate_general_parameters(self):
        # general config
        self._add_parameter(wd.JDPHS)
        self._add_parameter(wd.IFCGS)
        self._add_parameter(wd.MODE)
        self._add_parameter(wd.ICOR1)
        self._add_parameter(wd.ICOR2)

        # system params
        self._add_parameter(wd.HJD0)
        self._add_parameter(wd.PZERO)
        self._add_parameter(wd.DPDT)
        self._add_parameter(wd.PSHIFT)
        self._add_parameter(wd.DELPH)
        self._add_parameter(wd.NGA)
        self._add_parameter(wd.E)
        self._add_parameter(wd.A)
        self._add_parameter(wd.F1)
        self._add_parameter(wd.F2)
        self._add_parameter(wd.VGA)
        self._add_parameter(wd.XINCL)
        self._add_parameter(wd.TAVH)
        self._add_parameter(wd.TAVC)
        self._add_parameter(wd.PHSV)
        self._add_parameter(wd.PCSV)
        self._add_parameter(wd.RM)
        self._add_parameter(wd.PERR)
        self._add_parameter(wd.THE)
        self._add_parameter(wd.ABUNIN)

        # surface params
        self._add_parameter(wd.IFAT1)
        self._add_parameter(wd.IFAT2)
        self._add_parameter(wd.GR1)
        self._add_parameter(wd.GR2)

        self._add_parameter(wd.IPB)
        self._add_parameter(wd.MREF)
        self._add_parameter(wd.NREF)
        self._add_parameter(wd.N1)
        self._add_parameter(wd.N2)
        self._add_parameter(wd.ALB1)
        self._add_parameter(wd.ALB2)
        self._add_parameter(wd.LD1)
        self._add_parameter(wd.LD2)
        self._add_parameter(wd.XBOL1)
        self._add_parameter(wd.XBOL2)
        self._add_parameter(wd.YBOL1)
        self._add_parameter(wd.YBOL2)

        # spot params
        self._add_parameter(wd.NOMAX)
        self._add_parameter(wd.KSPEV)
        self._add_parameter(wd.KSPOT)
        self._add_parameter(wd.FSPOT1)
        self._add_parameter(wd.FSPOT2)
        self._add_parameter(wd.IFSMV1)
        self._add_parameter(wd.IFSMV2)

        # third body
        self._add_parameter(wd.IF3B)
        self._add_parameter(wd.A3B)
        self._add_parameter(wd.P3B)
        self._add_parameter(wd.XINCL3B)
        self._add_parameter(wd.E3B)
        self._add_parameter(wd.PERR3B)
        self._add_parameter(wd.TC3B)

    def add_spot(self, star, xlat, xlong, radsp, temsp, tstart, tmax1, tmax2, tfinal):
        spot_container = _ParameterContainer("StarSpots")

        spot_container._add_parameter(wd.XLAT, value=xlat)
        spot_container._add_parameter(wd.XLONG, value=xlong)
        spot_container._add_parameter(wd.RADSP, value=radsp)
        spot_container._add_parameter(wd.TEMSP, value=temsp)
        spot_container._add_parameter(wd.TSTART, value=tstart)
        spot_container._add_parameter(wd.TMAX1, value=tmax1)
        spot_container._add_parameter(wd.TMAX2, value=tmax2)
        spot_container._add_parameter(wd.TFINAL, value=tfinal)

        if star == 1:
            self.star1_spots.append(spot_container)
        elif star == 2:
            self.star2_spots.append(spot_container)

    def remove_spot(self, star, index):
        if star == 1:
            self.star1_spots.pop(index)
        elif star == 2:
            self.star2_spots.pop(index)

    def reset_spots(self):
        self.star1_spots = []
        self.star2_spots = []

    def __str__(self):
        output = _ParameterContainer.__str__(self) + "\n\nStar 1 spots:\n"

        for spot in self.star1_spots:
            output = output + str(spot)

        output = output + "\nStar 2 spots:\n"

        for spot in self.star2_spots:
            output = output + str(spot)

        return output

    def __repr__(self):
        output = _ParameterContainer.__repr__(self)[:-1] + \
                 ", star1 spots: " + str(len(self.star1_spots)) + \
                 ", star2 spots: " + str(len(self.star2_spots)) + ">"

        return output


class LCParameterContainer(_CommonParameterContainer):

    def __init__(self):
        _CommonParameterContainer.__init__(self, name="LC")
        self.synthetic_curve = None
        self._populate_lc_parameters()
        self.star1_lines = []
        self.star2_lines = []
        self.eclipse_timings = None

    def _populate_lc_parameters(self):
        self._add_parameter(wd.DPERDT_LC)
        self._add_parameter(wd.VUNIT_LC)
        self._add_parameter(wd.DPCLOG_LC)

        # noise
        self._add_parameter(wd.STDEV)
        self._add_parameter(wd.NOISE)
        self._add_parameter(wd.SEED, value=138472375)

        # steps
        self._add_parameter(wd.HJDST)
        self._add_parameter(wd.HJDSP)
        self._add_parameter(wd.HJDIN)
        self._add_parameter(wd.PHSTRT)
        self._add_parameter(wd.PHSTOP)
        self._add_parameter(wd.PHIN)
        self._add_parameter(wd.PHN, value=0.25)

        # temperature estimation params
        self._add_parameter(wd.PHOBS)
        self._add_parameter(wd.LSP)
        self._add_parameter(wd.TOBS)

        # line profile parameters
        self._add_parameter(wd.BINWM1, value=1e-05)
        self._add_parameter(wd.SC1, value=1.0)
        self._add_parameter(wd.SL1, value=0.0)
        self._add_parameter(wd.NF1, value=1)
        self._add_parameter(wd.BINWM2, value=1e-05)
        self._add_parameter(wd.SC2, value=1.0)
        self._add_parameter(wd.SL2, value=0.0)
        self._add_parameter(wd.NF2, value=1)

        # synthetic curve params
        self.synthetic_curve = _ParameterContainer("SyntheticCurve")
        self.synthetic_curve._add_parameter(wd.IBAND)
        self.synthetic_curve._add_parameter(wd.HLA_LC)
        self.synthetic_curve._add_parameter(wd.CLA_LC)
        self.synthetic_curve._add_parameter(wd.X1A)
        self.synthetic_curve._add_parameter(wd.X2A)
        self.synthetic_curve._add_parameter(wd.Y1A)
        self.synthetic_curve._add_parameter(wd.Y2A)
        self.synthetic_curve._add_parameter(wd.EL3A)
        self.synthetic_curve._add_parameter(wd.OPSFA_LC)
        self.synthetic_curve._add_parameter(wd.ZERO)
        self.synthetic_curve._add_parameter(wd.FACTOR)
        self.synthetic_curve._add_parameter(wd.WLA)
        self.synthetic_curve._add_parameter(wd.AEXTINC)
        self.synthetic_curve._add_parameter(wd.CALIB)

        self.set_dummy_synthetic_curve()

    def set_synthetic_curve(self, iband, hl, cl, xh, xc, yh, yc, el3, opsf, zero, factor, wl, aextinc, calib):
        self.synthetic_curve[wd.IBAND] = iband
        self.synthetic_curve[wd.HLA_LC] = hl
        self.synthetic_curve[wd.CLA_LC] = cl
        self.synthetic_curve[wd.X1A] = xh
        self.synthetic_curve[wd.X2A] = xc
        self.synthetic_curve[wd.Y1A] = yh
        self.synthetic_curve[wd.Y2A] = yc
        self.synthetic_curve[wd.EL3A] = el3
        self.synthetic_curve[wd.OPSFA_LC] = opsf
        self.synthetic_curve[wd.ZERO] = zero
        self.synthetic_curve[wd.FACTOR] = factor
        self.synthetic_curve[wd.WLA] = wl
        self.synthetic_curve[wd.AEXTINC] = aextinc
        self.synthetic_curve[wd.CALIB] = calib

    def set_dummy_synthetic_curve(self):
        self.synthetic_curve[wd.IBAND] = 7
        self.synthetic_curve[wd.HLA_LC] = 1.0
        self.synthetic_curve[wd.CLA_LC] = 1.0
        self.synthetic_curve[wd.X1A] = 0.0
        self.synthetic_curve[wd.X2A] = 0.0
        self.synthetic_curve[wd.Y1A] = 0.0
        self.synthetic_curve[wd.Y2A] = 0.0
        self.synthetic_curve[wd.EL3A] = 0.0
        self.synthetic_curve[wd.OPSFA_LC] = 0.0
        self.synthetic_curve[wd.ZERO] = 8.0
        self.synthetic_curve[wd.FACTOR] = 1.0
        self.synthetic_curve[wd.WLA] = 0.55
        self.synthetic_curve[wd.AEXTINC] = 0.0
        self.synthetic_curve[wd.CALIB] = 0.0

    def add_spectral_line(self, star, wll, ewid, depth, kks):
        line = _ParameterContainer("SpectralLine")

        line._add_parameter(wd.WLL, value=wll)
        line._add_parameter(wd.EWID, value=ewid)
        line._add_parameter(wd.DEPTH, value=depth)
        line._add_parameter(wd.KKS, value=kks)

        if star == 1:
            self.star1_lines.append(line)
        elif star == 2:
            self.star2_lines.append(line)

    def remove_spectral_line(self, star, index):
        if star == 1:
            self.star1_lines.pop(index)
        elif star == 2:
            self.star2_lines.pop(index)

    def reset_spectral_lines(self):
        self.star1_lines = []
        self.star2_lines = []

    def add_eclipse_times(self, times, types):
        et = _ParameterContainer("EclipseTimes")

        et._add_data(times, types)

        self.eclipse_timings = et

    def remove_eclipse_times(self):
        self.eclipse_timings = None

    def __str__(self):
        output = _CommonParameterContainer.__str__(self) + "\nStar1 spectral lines:\n"
        for line in self.star1_lines:
            output = output + str(line)

        output = output + "\nStar2 spectral lines:\n"
        for line in self.star2_lines:
            output = output + str(line)

        output = output + "\n\nEclipse Timings: " + str(self.eclipse_timings)

        return output

    def __repr__(self):
        ets = 0
        if self.eclipse_timings is not None:
            ets = 1

        output = _CommonParameterContainer.__repr__(self)[:-1] + \
                 ", star1 lines: " + str(len(self.star1_lines)) + \
                 ", star2 lines: " + str(len(self.star2_lines)) + \
                 ", eclipse timings: " + str(ets) + ">"
        return output


class DCParameterContainer(_CommonParameterContainer):

    def __init__(self):
        _CommonParameterContainer.__init__(self, name="DC")
        self.light_curves = []
        self.velocity_curves = [None, None]
        self.eclipse_timings = None
        self.dels = None
        self.keeps = None

        self._populate_dc_parameters()
        self.reset_dels()
        self.reset_keeps()

    def _populate_dc_parameters(self):
        self._add_parameter(wd.DPERDT_DC)
        self._add_parameter(wd.VUNIT_DC)
        self._add_parameter(wd.DPCLOG_DC)

        # general dc params
        self._add_parameter(wd.IFVC1, value=0)
        self._add_parameter(wd.IFVC2, value=0)
        self._add_parameter(wd.NLC, value=0)
        self._add_parameter(wd.IFTIME, value=0)
        self._add_parameter(wd.KO, value=0)
        self._add_parameter(wd.KDISK, value=0)
        self._add_parameter(wd.ISYM, value=1)
        self._add_parameter(wd.NPPL, value=1)
        self._add_parameter(wd.IFDER, value=1)
        self._add_parameter(wd.IFLCIN, value=0)
        self._add_parameter(wd.IFOC, value=1)
        self._add_parameter(wd.MAGLITE, value=None)
        self._add_parameter(wd.LINKEXT, value=None)
        self._add_parameter(wd.DESEXTINC, value=None)
        self._add_parameter(wd.N1L, value=None)
        self._add_parameter(wd.N2L, value=None)

        # which spots to fit?
        self._add_parameter(wd.KSPA, value=0)
        self._add_parameter(wd.NSPA, value=0)
        self._add_parameter(wd.KSPB, value=0)
        self._add_parameter(wd.NSPB, value=0)

    def reset_dels(self):
        # DEL's, they are filled with default values from WD manual example
        dels = _ParameterContainer("DELs")

        dels._add_parameter(wd.DEL_SPOT_A_LAT, value=0.02)
        dels._add_parameter(wd.DEL_SPOT_A_LONG, value=0.02)
        dels._add_parameter(wd.DEL_SPOT_A_RAD, value=0.001)
        dels._add_parameter(wd.DEL_SPOT_A_TEMPF, value=0.02)

        dels._add_parameter(wd.DEL_SPOT_B_LAT, value=0.02)
        dels._add_parameter(wd.DEL_SPOT_B_LONG, value=0.02)
        dels._add_parameter(wd.DEL_SPOT_B_RAD, value=0.001)
        dels._add_parameter(wd.DEL_SPOT_B_TEMPF, value=0.02)

        dels._add_parameter(wd.DEL_A, value=0.05)
        dels._add_parameter(wd.DEL_E, value=0.001)
        dels._add_parameter(wd.DEL_PERR, value=0.01)
        dels._add_parameter(wd.DEL_F1, value=0.01)
        dels._add_parameter(wd.DEL_F2, value=0.01)
        dels._add_parameter(wd.DEL_PSHIFT, value=0.002)
        dels._add_parameter(wd.DEL_XINCL, value=0.2)
        dels._add_parameter(wd.DEL_G1, value=0.01)
        dels._add_parameter(wd.DEL_G2, value=0.01)
        dels._add_parameter(wd.DEL_TAVH, value=0.02)
        dels._add_parameter(wd.DEL_TAVC, value=0.02)

        dels._add_parameter(wd.DEL_ALB1, value=0.05)
        dels._add_parameter(wd.DEL_ALB2, value=0.05)
        dels._add_parameter(wd.DEL_PHSV, value=0.02)
        dels._add_parameter(wd.DEL_PCSV, value=0.02)
        dels._add_parameter(wd.DEL_RM, value=0.003)
        dels._add_parameter(wd.DEL_HLA, value=0.01)
        dels._add_parameter(wd.DEL_CLA, value=0.01)
        dels._add_parameter(wd.DEL_X1A, value=0.01)
        dels._add_parameter(wd.DEL_X2A, value=0.01)

        self.dels = dels

    def reset_keeps(self):
        # KEEP's, all of them are off by default
        keeps = _ParameterContainer("MainSet")

        keeps._add_parameter(wd.KEEP_SPOT_A_LAT, value=1)
        keeps._add_parameter(wd.KEEP_SPOT_A_LONG, value=1)
        keeps._add_parameter(wd.KEEP_SPOT_A_RAD, value=1)
        keeps._add_parameter(wd.KEEP_SPOT_A_TEMPF, value=1)

        keeps._add_parameter(wd.KEEP_SPOT_B_LAT, value=1)
        keeps._add_parameter(wd.KEEP_SPOT_B_LONG, value=1)
        keeps._add_parameter(wd.KEEP_SPOT_B_RAD, value=1)
        keeps._add_parameter(wd.KEEP_SPOT_B_TEMPF, value=1)

        keeps._add_parameter(wd.KEEP_A, value=1)
        keeps._add_parameter(wd.KEEP_E, value=1)
        keeps._add_parameter(wd.KEEP_PERR, value=1)
        keeps._add_parameter(wd.KEEP_F1, value=1)
        keeps._add_parameter(wd.KEEP_F2, value=1)
        keeps._add_parameter(wd.KEEP_PSHIFT, value=1)
        keeps._add_parameter(wd.KEEP_VGA, value=1)
        keeps._add_parameter(wd.KEEP_XINCL, value=1)
        keeps._add_parameter(wd.KEEP_G1, value=1)
        keeps._add_parameter(wd.KEEP_G2, value=1)
        keeps._add_parameter(wd.KEEP_TAVC, value=1)
        keeps._add_parameter(wd.KEEP_TAVH, value=1)
        keeps._add_parameter(wd.KEEP_ALB1, value=1)
        keeps._add_parameter(wd.KEEP_ALB2, value=1)
        keeps._add_parameter(wd.KEEP_PHSV, value=1)
        keeps._add_parameter(wd.KEEP_PCSV, value=1)
        keeps._add_parameter(wd.KEEP_RM, value=1)
        keeps._add_parameter(wd.KEEP_HJD0, value=1)
        keeps._add_parameter(wd.KEEP_PZERO, value=1)
        keeps._add_parameter(wd.KEEP_DPDT, value=1)
        keeps._add_parameter(wd.KEEP_DPERDT, value=1)
        keeps._add_parameter(wd.KEEP_A3B, value=1)
        keeps._add_parameter(wd.KEEP_P3B, value=1)
        keeps._add_parameter(wd.KEEP_XINCL3B, value=1)
        keeps._add_parameter(wd.KEEP_E3B, value=1)
        keeps._add_parameter(wd.KEEP_PERR3B, value=1)
        keeps._add_parameter(wd.KEEP_T03B, value=1)
        keeps._add_parameter(wd.KEEP_DPCLOG, value=1)
        keeps._add_parameter(wd.KEEP_DESEXTINC, value=1)

        keeps._add_parameter(wd.KEEP_SPOT_A_TSTART, value=1)
        keeps._add_parameter(wd.KEEP_SPOT_A_TMAX1, value=1)
        keeps._add_parameter(wd.KEEP_SPOT_A_TMAX2, value=1)
        keeps._add_parameter(wd.KEEP_SPOT_A_TEND, value=1)

        keeps._add_parameter(wd.KEEP_SPOT_B_TSTART, value=1)
        keeps._add_parameter(wd.KEEP_SPOT_B_TMAX1, value=1)
        keeps._add_parameter(wd.KEEP_SPOT_B_TMAX2, value=1)
        keeps._add_parameter(wd.KEEP_SPOT_B_TEND, value=1)

        keeps._add_parameter(wd.KEEP_HLA, value=1)
        keeps._add_parameter(wd.KEEP_CLA, value=1)
        keeps._add_parameter(wd.KEEP_X1A, value=1)
        keeps._add_parameter(wd.KEEP_X2A, value=1)
        keeps._add_parameter(wd.KEEP_EL3A, value=1)

        # iteration params
        keeps._add_parameter(wd.KEEP_NITER, value=1)
        keeps._add_parameter(wd.KEEP_XLAMDA, value=1e-05)
        keeps._add_parameter(wd.KEEP_VLR, value=1.0)

        self.keeps = keeps

    def add_light_curve(self, iband, hla, cla, x1a, x2a, y1a, y2a, opsfa, sigma,
                        ksd, el3a, noise, aextinc, calib, times, observations, weights,
                        wla, xunit, spha1, spha2, spha3, spha4 ):

        lc = _ParameterContainer("LightCurve")

        lc._add_parameter(wd.IBAND, value=iband)
        lc._add_parameter(wd.HLA_DC, value=hla)
        lc._add_parameter(wd.CLA_DC, value=cla)
        lc._add_parameter(wd.X1A, value=x1a)
        lc._add_parameter(wd.X2A, value=x2a)
        lc._add_parameter(wd.Y1A, value=y1a)
        lc._add_parameter(wd.Y2A, value=y2a)
        lc._add_parameter(wd.OPSFA_DC, value=opsfa)
        lc._add_parameter(wd.CURVE_SIGMA, value=sigma)
        lc._add_parameter(wd.SPHAS1, value=spha1)
        lc._add_parameter(wd.SPHAS2, value=spha2)
        lc._add_parameter(wd.SPHAS3, value=spha3)
        lc._add_parameter(wd.SPHAS4, value=spha4)
        lc._add_parameter(wd.CURVE_KSD, value=ksd)
        lc._add_parameter(wd.LIGHT_WLA_DC, value=wla)
        lc._add_parameter(wd.EL3A, value=el3a)
        lc._add_parameter(wd.NOISE, value=noise)
        lc._add_parameter(wd.AEXTINC, value=aextinc)
        lc._add_parameter(wd.XUNIT, value=xunit)
        lc._add_parameter(wd.CALIB, value=calib)

        lc._add_data(times, observations, weights)

        self.light_curves.append(lc)
        self[wd.NLC] = len(self.light_curves)

    def remove_light_curve(self, index):
        self.light_curves.pop(index)
        self[wd.NLC] = len(self.light_curves)

    def reset_light_curves(self):
        self.light_curves = []
        self[wd.NLC] = 0

    def add_velocity_curve(self, star, sigma, ksd, wla, times, observations, weights,
                           iband=7, hla=1, cla=1, x1a=0, x2a=0, y1a=0, y2a=0, opsfa=0,
                           sphas1=0.05, sphas2=0.45, sphas3=0.55, sphas4=0.95):

        vc = _ParameterContainer("VelocityCurve")

        vc._add_parameter(wd.IBAND, value=iband)
        vc._add_parameter(wd.HLA_DC, value=hla)
        vc._add_parameter(wd.CLA_DC, value=cla)
        vc._add_parameter(wd.X1A, value=x1a)
        vc._add_parameter(wd.X2A, value=x2a)
        vc._add_parameter(wd.Y1A, value=y1a)
        vc._add_parameter(wd.Y2A, value=y2a)
        vc._add_parameter(wd.OPSFA_DC, value=opsfa)
        vc._add_parameter(wd.CURVE_SIGMA, value=sigma)
        vc._add_parameter(wd.SPHAS1, value=sphas1)
        vc._add_parameter(wd.SPHAS2, value=sphas2)
        vc._add_parameter(wd.SPHAS3, value=sphas3)
        vc._add_parameter(wd.SPHAS4, value=sphas4)
        vc._add_parameter(wd.CURVE_KSD, value=ksd)
        vc._add_parameter(wd.WLA, value=wla)

        vc._add_data(times, observations, weights)

        if star == 1:
            self[wd.IFVC1] = 1
            self.velocity_curves[0] = vc
        elif star == 2:
            self[wd.IFVC2] = 1
            self.velocity_curves[1] = vc

    def remove_velocity_curve(self, star):
        if star == 1:
            self[wd.IFVC1] = 0
            self.velocity_curves[0] = None
        elif star == 2:
            self[wd.IFVC2] = 0
            self.velocity_curves[1] = None

    def reset_velocity_curves(self):
        self.velocity_curves = [None, None]
        self[wd.IFVC1] = 0
        self[wd.IFVC2] = 0

    def add_eclipse_times(self, sigma, ksd, times, types, weights):

        et = _ParameterContainer("EclipseTimes")

        et._add_parameter(wd.ECLIPSE_SIGMA, value=sigma)
        et._add_parameter(wd.ECLIPSE_KSD, value=ksd)

        et._add_data(times, types, weights)

        self[wd.IFTIME] = 1
        self.eclipse_timings = et

    def remove_eclipse_times(self):
        self.eclipse_timings = None
        self[wd.IFTIME] = 0

    def __str__(self):
        output = _CommonParameterContainer.__str__(self) + "\nLight Curves:\n"
        for curve in self.light_curves:
            output = output + str(curve)

        output = output + "\n\nVelocity Curves:" \
                          "\nStar 1: " + str(self.velocity_curves[0]) + \
                          "\n---\nStar 2: " + str(self.velocity_curves[1]) + \
                          "\n\nEclipse Timings: " + str(self.eclipse_timings) + \
                          "\n\nKEEP's: \n" + str(self.keeps) + \
                          "\n\nDEL's: \n" + str(self.dels)

        return output

    def __repr__(self):
        ets = 0
        if self.eclipse_timings is not None:
            ets = 1

        output = _CommonParameterContainer.__repr__(self)[:-1] + \
                 ", light curves: " + str(len(self.light_curves)) + \
                 ", velocity curves: " + str(self[wd.IFVC1].get() + self[wd.IFVC2].get()) + \
                 ", eclipse timings: " + str(ets) + ">"
        return output
