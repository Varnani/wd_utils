from . import wd_constants
from . import wd_parameters as wd
from .wd_containers import Parameter
import math
import os
import subprocess
try:
    from itertools import zip_longest
except ImportError:  # Python 2 name
    from itertools import izip_longest as zip_longest


class _WDIO:
    def __init__(self, container, wd_path, wd_binary_name):
        self.parameters = container
        self._input = ""
        self._cwd = wd_path
        self._type = ""
        self._wd_binary_name = wd_binary_name

        # TODO implement error checking for common input errors
        self.warning = ""
        self.error = ""
        self.has_warning = False
        self.has_error = False

        self.process = None

    def set_working_directory(self, path):
        self._cwd = path

    def _get_input_path(self):
        return os.path.join(self._cwd, self._type + "in.active")

    def _get_output_path(self):
        return os.path.join(self._cwd, self._type + "out.active")

    def save(self):
        with open(self._get_input_path(), "w") as output:
            output.write(self._input)
        return self

    def run(self):
        cmd = os.path.join(self._cwd, self._wd_binary_name)
        if os.path.isfile(cmd):
            self.process = subprocess.Popen(cmd, cwd=self._cwd)
            self.process.wait()
            self.process = None
            return self
        else:
            raise IOError("Cannot find WD binary:\n" + cmd)

    @staticmethod
    def _zip_observations(*columns):
        # Most callers supply sized arrays. Check them before creating any
        # rows, keeping the existing zip loop for large observation tables.
        try:
            lengths = [len(column) for column in columns]
        except TypeError:
            # LC inputs may also be iterators, with no available length.
            def checked_rows():
                missing = object()
                for row in zip_longest(*columns, fillvalue=missing):
                    if any(value is missing for value in row):
                        raise ValueError("Observation columns must have the same length")
                    yield row

            return checked_rows()

        if len(set(lengths)) != 1:
            raise ValueError("Observation columns must have the same length")
        return zip(*columns)

    @staticmethod
    def _format_eccentricity(ipt):
        ipt = float(ipt.get())
        if ipt >= 1.0 or ipt < 0.0:
            raise ValueError("Invalid eccentricity value: " + repr(ipt))
        else:
            output = "{:6.5f}".format(ipt)
            if not output.startswith("0."):
                # wd might produce bogus and very large e numbers
                # or user might supply absurd values.
                # very large e values (e.g. 0.999995+) rounds to 1.00000
                # current logic will write it as .00000
                # and wd would happily read it as e = 0.
                # we error out here instead of formatting it correctly
                # because accepting the value serves no purpose.
                raise ValueError("Eccentricity rounds to 1.0: " + repr(ipt))
            return output[1:]

    def _format_spots(self):
        def _format_spot(spt):
            return spt[wd.XLAT].format() + \
                   spt[wd.XLONG].format() + \
                   spt[wd.RADSP].format() + \
                   spt[wd.TEMSP].format() + \
                   spt[wd.TSTART].format() + \
                   spt[wd.TMAX1].format() + \
                   spt[wd.TMAX2].format() + \
                   spt[wd.TFINAL].format() + "\n"

        star1_spot_lines = ""
        for spot in self.parameters.star1_spots:
            star1_spot_lines = star1_spot_lines + _format_spot(spot)

        star2_spot_lines = ""
        for spot in self.parameters.star2_spots:
            star2_spot_lines = star2_spot_lines + _format_spot(spot)

        return star1_spot_lines, star2_spot_lines

    @staticmethod
    def _slice_with_splitmap(line, splitmap, string=False):
        if splitmap[0] != 0:
            splitmap.insert(0, 0)
        splitted_line = []
        i = 0
        while i < len(splitmap) - 1:
            value = line[splitmap[i]:splitmap[i + 1]]
            value = value.rstrip(" ")
            value = value.strip(" ")
            splitted_line.append(_WDIO._tidy_value(value, string=string))
            i = i + 1

        return splitted_line

    @staticmethod
    def _tidy_value(value, string=False):
        if string:
            return value
        else:
            if "*" in value:
                return float("nan")
            else:
                try:
                    return float(value.replace("D", "e"))
                except ValueError:
                    return value

    @staticmethod
    def _tidy_table(table):
        if len(table) == 0:
            return []
        columns = [[] for _ in table[0]]
        for line in table:
            for index, data in enumerate(line):
                columns[index].append(data)
        return columns

    @staticmethod
    def _parse_row(line, splitmap=None, string=False):
        if splitmap is not None:
            return _WDIO._slice_with_splitmap(line, splitmap, string=string)

        row = []
        for value in line.split():
            row.append(_WDIO._tidy_value(value, string=string))
        return row

    @staticmethod
    def _is_empty_line(line):
        # true for an empty or whitespace only line
        return line.strip() == ""

    @staticmethod
    def _read_table(source, header, offset=1, occurence=1, splitmap=None, tidy=True, string=False):
        table = []
        parsing_table = False
        start = 0
        occured = 0
        with open(source, "r") as src:
            for line in src:
                if header in line:
                    occured = occured + 1
                    if occured == occurence:
                        parsing_table = True
                if parsing_table is True:
                    if start < offset:
                        start = start + 1
                    else:
                        if _WDIO._is_empty_line(line):
                            break
                        else:
                            table.append(_WDIO._parse_row(line, splitmap, string=string))

        if tidy:
            return _WDIO._tidy_table(table)
        else:
            return table

    @staticmethod
    def _read_table_from_back(source, header, offset=1, splitmap=None, tidy=True, string=False):
        # finds last occurence of the table in file
        with open(source, "r") as src:
            lines = src.readlines()

        header_idx = -1
        line_count = len(lines)
        file_idx = line_count - 1
        while file_idx >= 0:
            if header in lines[file_idx]:
                header_idx = file_idx
                break
            file_idx = file_idx - 1

        table = []
        if header_idx != -1:
            idx = header_idx + offset
            while idx < line_count:
                line = lines[idx]
                if _WDIO._is_empty_line(line):
                    break
                else:
                    table.append(_WDIO._parse_row(line, splitmap, string=string))
                idx = idx + 1

        if tidy:
            return _WDIO._tidy_table(table)
        else:
            return table

    @staticmethod
    def _read_all_tables(source, header, offset=1, splitmap=None, tidy=True, string=False):
        with open(source, "r") as src:
            splitted_source = src.read().split(header)

        if len(splitted_source) == 1:
            return []

        splitted_source.pop(0)  # we do not care about prior data
        tables = []

        for segment in splitted_source:
            splitted_segment = segment.split("\n")
            current_offset = 0
            while offset > current_offset:
                splitted_segment.pop(0)
                current_offset = current_offset + 1
            table = []
            for line in splitted_segment:
                if _WDIO._is_empty_line(line):
                    break
                else:
                    table.append(_WDIO._parse_row(line, splitmap, string=string))
            if tidy:
                tables.append(_WDIO._tidy_table(table))
            else:
                tables.append(table)
        return tables

    def check_container_type(self):
        expectation = None
        if self._type == "lc":
            expectation = "LC"
        elif self._type == "dc":
            expectation = "DC"

        if self.parameters.name != expectation:
            raise TypeError("Expected container: " + expectation + "\n"
                            "Found container: " + self.parameters.name)

    def __str__(self):
        return self._input


class LCIO(_WDIO):
    def __init__(self, container, wd_path=os.getcwd(), lc_binary_name="LC"):
        _WDIO.__init__(self, container, wd_path=wd_path, wd_binary_name=lc_binary_name)
        self._type = "lc"
        self.check_container_type()

    def _fill_input(self, mpage, ktstep=0):

        self.parameters.check_values()

        line1 = str(mpage) + " " + \
                self.parameters[wd.NREF].format() + " " + \
                self.parameters[wd.MREF].format() + " " + \
                self.parameters[wd.IFSMV1].format() + " " + \
                self.parameters[wd.IFSMV2].format() + " " + \
                self.parameters[wd.ICOR1].format() + " " + \
                self.parameters[wd.ICOR2].format() + " " + \
                self.parameters[wd.IF3B].format() + " " + \
                self.parameters[wd.LD1].format() + " " + \
                self.parameters[wd.LD2].format() + " " + \
                self.parameters[wd.KSPEV].format() + " " + \
                self.parameters[wd.KSPOT].format() + " " + \
                self.parameters[wd.NOMAX].format() + " " + \
                self.parameters[wd.IFCGS].format() + " " + \
                ((" " * (6 - len(str(ktstep)))) + str(ktstep)) + "\n"

        line2 = self.parameters[wd.JDPHS].format() + \
                self.parameters[wd.HJD0].format() + \
                self.parameters[wd.PZERO].format() + \
                self.parameters[wd.DPDT].format() + \
                self.parameters[wd.PSHIFT].format() + \
                self.parameters[wd.DELPH].format() + \
                self.parameters[wd.NGA].format() + \
                self.parameters[wd.STDEV].format() + \
                self.parameters[wd.NOISE].format() + \
                self.parameters[wd.SEED].format() + "\n"

        line3 = self.parameters[wd.HJDST].format() + \
                self.parameters[wd.HJDSP].format() + \
                self.parameters[wd.HJDIN].format() + \
                self.parameters[wd.PHSTRT].format() + \
                self.parameters[wd.PHSTOP].format() + \
                self.parameters[wd.PHIN].format() + \
                self.parameters[wd.PHN].format() + \
                self.parameters[wd.PHOBS].format() + \
                self.parameters[wd.LSP].format() + \
                self.parameters[wd.TOBS].format() + "\n"

        line4 = self.parameters[wd.MODE].format() + \
                self.parameters[wd.IPB].format() + \
                self.parameters[wd.IFAT1].format() + \
                self.parameters[wd.IFAT2].format() + \
                self.parameters[wd.N1].format() + \
                self.parameters[wd.N2].format() + \
                self.parameters[wd.PERR].format() + \
                self.parameters[wd.DPERDT_LC].format() + \
                self.parameters[wd.THE].format() + \
                self.parameters[wd.VUNIT_LC].format() + "\n"

        line5 = self._format_eccentricity(self.parameters[wd.E]) + \
                self.parameters[wd.A].format() + \
                self.parameters[wd.F1].format() + \
                self.parameters[wd.F2].format() + \
                self.parameters[wd.VGA].format() + \
                self.parameters[wd.XINCL].format() + \
                self.parameters[wd.GR1].format() + \
                self.parameters[wd.GR2].format() + \
                self.parameters[wd.ABUNIN].format() + \
                self.parameters[wd.FSPOT1].format() + \
                self.parameters[wd.FSPOT2].format() + "\n"

        tavh_n = Parameter(wd.TAVH_N, self.parameters[wd.TAVH].get() / 10000.0)
        tavc_n = Parameter(wd.TAVC_N_LC, self.parameters[wd.TAVC].get() / 10000.0)

        line6 = tavh_n.format() + " " + \
                tavc_n.format() + \
                self.parameters[wd.ALB1].format() + \
                self.parameters[wd.ALB2].format() + \
                self.parameters[wd.PHSV].format() + \
                self.parameters[wd.PCSV].format() + \
                self.parameters[wd.RM].format() + \
                self.parameters[wd.XBOL1].format() + \
                self.parameters[wd.XBOL2].format() + \
                self.parameters[wd.YBOL1].format() + \
                self.parameters[wd.YBOL2].format() + \
                self.parameters[wd.DPCLOG_LC].format() + "\n"

        line7 = self.parameters[wd.A3B].format() + \
                self.parameters[wd.P3B].format() + \
                self.parameters[wd.XINCL3B].format() + \
                self.parameters[wd.E3B].format() + \
                self.parameters[wd.PERR3B].format() + \
                self.parameters[wd.TC3B].format() + "\n"

        line8 = self.parameters.synthetic_curve[wd.IBAND].format() + \
                self.parameters.synthetic_curve[wd.HLA_LC].format() + \
                self.parameters.synthetic_curve[wd.CLA_LC].format() + \
                self.parameters.synthetic_curve[wd.X1A].format() + \
                self.parameters.synthetic_curve[wd.X2A].format() + \
                self.parameters.synthetic_curve[wd.Y1A].format() + \
                self.parameters.synthetic_curve[wd.Y2A].format() + \
                self.parameters.synthetic_curve[wd.EL3A].format() + \
                self.parameters.synthetic_curve[wd.OPSFA_LC].format() + \
                self.parameters.synthetic_curve[wd.ZERO].format() + \
                self.parameters.synthetic_curve[wd.FACTOR].format() + \
                self.parameters.synthetic_curve[wd.WLA].format() + \
                self.parameters.synthetic_curve[wd.AEXTINC].format() + \
                self.parameters.synthetic_curve[wd.CALIB].format() + "\n"

        star1_line_profiles = ""
        star2_line_profiles = ""

        if mpage == 3:
            star1_line_profiles = self.parameters[wd.BINWM1].format() + \
                                  self.parameters[wd.SC1].format() + \
                                  self.parameters[wd.SL1].format() + \
                                  self.parameters[wd.NF1].format() + "\n"

            for line in self.parameters.star1_lines:
                star1_line_profiles = star1_line_profiles + \
                                      line[wd.WLL].format() + \
                                      line[wd.EWID].format() + \
                                      line[wd.DEPTH].format() + \
                                      line[wd.KKS].format() + "\n"

            star1_line_profiles = star1_line_profiles + "-1.\n"

            star2_line_profiles = self.parameters[wd.BINWM2].format() + \
                                  self.parameters[wd.SC2].format() + \
                                  self.parameters[wd.SL2].format() + \
                                  self.parameters[wd.NF2].format() + "\n"

            for line in self.parameters.star2_lines:
                star2_line_profiles = star2_line_profiles + \
                                      line[wd.WLL].format() + \
                                      line[wd.EWID].format() + \
                                      line[wd.DEPTH].format() + \
                                      line[wd.KKS].format() + "\n"

            star2_line_profiles = star2_line_profiles + "-1.\n"

        star1_spots, star2_spots = self._format_spots()

        eclipse_data = ""
        if mpage == 6 and ktstep == 0:

            if self.parameters.eclipse_timings is None:
                raise ValueError("Eclipse times must be provided for mpage: 6, ktstep: 0")

            jd_formatter = Parameter(wd.JD)
            type_formatter = Parameter(wd.TYPE)

            jd_list, type_list = self.parameters.eclipse_timings.data

            for data in self._zip_observations(jd_list, type_list):
                jd_formatter.set(data[0])
                type_formatter.set(data[1])

                eclipse_data = eclipse_data + jd_formatter.format() + type_formatter.format() + "\n"

            eclipse_data = eclipse_data + "-10000.\n"

        self._input = line1 + line2 + line3 + line4 + line5 + line6 + line7 + line8 + \
                star1_line_profiles + star2_line_profiles + \
                star1_spots + \
                "300.00000  0.00000  0.00000  0.00000       0.00000       0.00000       0.00000       0.00000\n" + \
                star2_spots + \
                "300.00000  0.00000  0.00000  0.00000       0.00000       0.00000       0.00000       0.00000\n" + \
                "150.\n" + \
                eclipse_data + \
                "9"

        return self

    def fill_for_synthetic_light_curve(self):
        return self._fill_input(1)

    def fill_for_synthetic_velocity_curve(self):
        return self._fill_input(2)

    def fill_for_spectral_lines(self):
        return self._fill_input(3)

    def fill_for_component_dimensions(self):
        return self._fill_input(4)

    def fill_for_star_positions(self):
        return self._fill_input(5)

    def fill_for_etv(self):
        return self._fill_input(6)

    def fill_for_conjunction(self, ktstep):
        return self._fill_input(6, ktstep=ktstep)

    def read_synthetic_light_curve(self):
        lc = self._read_table(self._get_output_path(),
                              "      JD               Phase     light 1       light 2")
        return lc

    def read_cgs_synthetic_light_curve(self):
        lc = self._read_table(self._get_output_path(),
                              "      JD               Phase       cgs1          cgs2          cgstot")
        return lc

    def read_synthetic_velocity_curve(self):
        vc = self._read_table(self._get_output_path(),
                              "      JD              Phase     V Rad 1")
        return vc

    def read_spectral_lines(self):
        star1_spec_lines = self._read_all_tables(self._get_output_path(),
                                                 "                              star 1\n",
                                                 offset=2)
        star2_spec_lines = self._read_all_tables(self._get_output_path(),
                                                 "                              star 2\n",
                                                 offset=2)
        return star1_spec_lines, star2_spec_lines

    def read_component_dimensions(self):
        dimensions = self._read_table(self._get_output_path(),
                                      "      JD             Phase     r1pol      r1pt")
        return dimensions

    def read_star_positions(self):
        positions = self._read_all_tables(self._get_output_path(),
                                          "   Y Sky Coordinate    Z Sky Coordinate\n")
        return positions

    def read_etv(self):
        etv = self._read_table(self._get_output_path(),
                               "eclipse timing   type         wt.",
                               offset=2)
        return etv

    def read_conjunction(self):
        conjunction = self._read_table(self._get_output_path(),
                                       "conj. time   type         wt.",
                                       offset=2)
        return conjunction

    def read_abs_params(self):
        abs_params = self._read_table(self._get_output_path(),
                                       " Star         M/Msun   (Mean Radius)/Rsun     M Bol    Log g (cgs)")

        teffs = self._read_table(self._get_output_path(),
                                       "  T1      T2     Alb 1  Alb 2")
        sma = self._read_table(self._get_output_path(),
                                       "  ecc     s-m axis       F1         F2       Vgam")
        lds = self._read_table(self._get_output_path(),
                                       "band      x1        x2        y1        y2")
        lums = self._read_table(self._get_output_path(),
                                       "band         L1           L2         x1      x2      y1      y2")
        return abs_params, teffs, sma, lds, lums

    def read_K1_2_params(self):
        par_set_1 = self._read_table(self._get_output_path(),
                                       "JDPHS     J.D. zero       P zero           dPdt      Ph. shift")
        par_set_2 = self._read_table(self._get_output_path(),
                                       "  ecc     s-m axis       F1         F2       Vgam       Incl")
        par_set_3 = self._read_table(self._get_output_path(),
                                       "  T1      T2     Alb 1  Alb 2    Pot 1        Pot 2           M2/M1")

        p, e, a, i, q = float(par_set_1[2][0]), float(par_set_2[0][0]), float(par_set_2[1][0]), \
                         float(par_set_2[5][0]), float(par_set_3[6][0])
        return p, e, a, i, q


class DCIO(_WDIO):
    def __init__(self, container, wd_path=os.getcwd(), dc_binary_name="DC"):
        _WDIO.__init__(self, container, wd_path=wd_path, wd_binary_name=dc_binary_name)
        self._type = "dc"
        self.check_container_type()

    def fill_for_solution(self):
        # this method calculates the size of the input file first
        # then creates a buffer and uses that buffer for string storage
        # to avoid string concatenation.
        # we rely on the fact that every observation line's length is fixed
        # to implement this.

        # light / velocity curves: 14 + 11 +  8 + newline = 34 chars
        # eclipse timings:         14 +  6 + 13 + newline = 34 chars
        observation_line_length = 34
        end_of_data_line = "  -10001.00000\n"

        def _write_into_buffer(buffer, position, text):
            end = position + len(text)
            buffer[position:end] = text.encode("ascii")
            return end

        def _write_lc_vc_data_into_buffer(buffer, position, x, y, w):
            time_formatter = Parameter(wd.TIME)
            observation_formatter = Parameter(wd.OBS)
            weight_formatter = Parameter(wd.WEIGHT)

            for xyw in self._zip_observations(x, y, w):
                time_formatter.set(xyw[0])
                observation_formatter.set(xyw[1])
                weight_formatter.set(xyw[2])

                data_line = time_formatter.format() + \
                            observation_formatter.format() + \
                            weight_formatter.format() + "\n"

                position = _write_into_buffer(buffer, position, data_line)

            return _write_into_buffer(buffer, position, end_of_data_line)

        def _write_eclipse_data_into_buffer(buffer, position, x, y, z):
            hjd_formatter = Parameter(wd.HJD)
            type_formatter = Parameter(wd.TYPE)
            weights_formatter = Parameter(wd.WEIGHTS)

            for xyz in self._zip_observations(x, y, z):
                hjd_formatter.set(xyz[0])
                type_formatter.set(xyz[1])
                weights_formatter.set(xyz[2])

                data_line = hjd_formatter.format() + \
                            type_formatter.format() + \
                            weights_formatter.format() + "\n"

                position = _write_into_buffer(buffer, position, data_line)

            return _write_into_buffer(buffer, position, end_of_data_line)

        def _format_keeps(keep):
            block1 = " " + keep[wd.KEEP_SPOT_A_LAT].format() + \
                     keep[wd.KEEP_SPOT_A_LONG].format() + \
                     keep[wd.KEEP_SPOT_A_RAD].format() + \
                     keep[wd.KEEP_SPOT_A_TEMPF].format() + " "

            block2 = keep[wd.KEEP_SPOT_B_LAT].format() + \
                     keep[wd.KEEP_SPOT_B_LONG].format() + \
                     keep[wd.KEEP_SPOT_B_RAD].format() + \
                     keep[wd.KEEP_SPOT_B_TEMPF].format() + " "

            block3 = keep[wd.KEEP_A].format() + \
                     keep[wd.KEEP_E].format() + \
                     keep[wd.KEEP_PERR].format() + \
                     keep[wd.KEEP_F1].format() + \
                     keep[wd.KEEP_F2].format() + \
                     keep[wd.KEEP_PSHIFT].format() + \
                     keep[wd.KEEP_VGA].format() + " "

            block4 = keep[wd.KEEP_XINCL].format() + \
                     keep[wd.KEEP_G1].format() + \
                     keep[wd.KEEP_G2].format() + \
                     keep[wd.KEEP_TAVH].format() + \
                     keep[wd.KEEP_TAVC].format() + " "

            block5 = keep[wd.KEEP_ALB1].format() + \
                     keep[wd.KEEP_ALB2].format() + \
                     keep[wd.KEEP_PHSV].format() + \
                     keep[wd.KEEP_PCSV].format() + \
                     keep[wd.KEEP_RM].format() + " "

            block6 = keep[wd.KEEP_HJD0].format() + \
                     keep[wd.KEEP_PZERO].format() + \
                     keep[wd.KEEP_DPDT].format() + \
                     keep[wd.KEEP_DPERDT].format() + \
                     keep[wd.KEEP_A3B].format() + " "

            block7 = keep[wd.KEEP_P3B].format() + \
                     keep[wd.KEEP_XINCL3B].format() + \
                     keep[wd.KEEP_E3B].format() + \
                     keep[wd.KEEP_PERR3B].format() + \
                     keep[wd.KEEP_T03B].format() + " "

            block8 = "11111 "  # unused block

            block9 = keep[wd.KEEP_DPCLOG].format() + \
                     keep[wd.KEEP_DESEXTINC].format() + \
                     keep[wd.KEEP_SPOT_A_TSTART].format() + \
                     keep[wd.KEEP_SPOT_A_TMAX1].format() + \
                     keep[wd.KEEP_SPOT_A_TMAX2].format() + " "

            block10 = keep[wd.KEEP_SPOT_A_TEND].format() + \
                      keep[wd.KEEP_SPOT_B_TSTART].format() + \
                      keep[wd.KEEP_SPOT_B_TMAX1].format() + \
                      keep[wd.KEEP_SPOT_B_TMAX2].format() + \
                      keep[wd.KEEP_SPOT_B_TEND].format() + " "

            block11 = "11111 "  # unused block

            block12 = keep[wd.KEEP_HLA].format() + \
                      keep[wd.KEEP_CLA].format() + \
                      keep[wd.KEEP_X1A].format() + \
                      keep[wd.KEEP_X2A].format() + \
                      keep[wd.KEEP_EL3A].format() + " "

            block13 = keep[wd.KEEP_NITER].format() + \
                      keep[wd.KEEP_XLAMDA].format() + \
                      keep[wd.KEEP_VLR].format() + "\n"

            return block1 + block2 + block3 + block4 + block5 + \
                   block6 + block7 + block8 + block9 + block10 + \
                   block11 + block12 + block13

        def _format_velocity_curve(vc):
            if vc is None:
                return ""

            else:
                vc_info_line = vc[wd.IBAND].format() + \
                               vc[wd.HLA_DC].format() + \
                               vc[wd.CLA_DC].format() + \
                               vc[wd.X1A].format() + \
                               vc[wd.X2A].format() + \
                               vc[wd.Y1A].format() + \
                               vc[wd.Y2A].format() + \
                               vc[wd.OPSFA_DC].format() + \
                               vc[wd.CURVE_SIGMA].format() + \
                               vc[wd.SPHAS1].format() + \
                               vc[wd.SPHAS2].format() + \
                               vc[wd.SPHAS3].format() + \
                               vc[wd.SPHAS4].format() + \
                               vc[wd.WLA].format() + \
                               vc[wd.CURVE_KSD].format() + "\n"

                return vc_info_line

        def _format_light_curve(lc):
            if lc is None:
                return "", ""

            else:
                lc_info_line = lc[wd.IBAND].format() + \
                               lc[wd.HLA_DC].format() + \
                               lc[wd.CLA_DC].format() + \
                               lc[wd.X1A].format() + \
                               lc[wd.X2A].format() + \
                               lc[wd.Y1A].format() + \
                               lc[wd.Y2A].format() + \
                               lc[wd.EL3A].format() + \
                               lc[wd.OPSFA_DC].format() + \
                               lc[wd.NOISE].format() + \
                               lc[wd.CURVE_SIGMA].format() + \
                               lc[wd.SPHAS1].format() + \
                               lc[wd.SPHAS2].format() + \
                               lc[wd.SPHAS3].format() + \
                               lc[wd.SPHAS4].format() + \
                               lc[wd.CURVE_KSD].format() + "\n"

                lc_extra_line = lc[wd.LIGHT_WLA_DC].format() + \
                                lc[wd.AEXTINC].format() + \
                                lc[wd.XUNIT].format() + \
                                lc[wd.CALIB].format() + "\n"

                return lc_info_line, lc_extra_line

        # all del's use same formatting

        del1 = " " + self.parameters.dels[wd.DEL_SPOT_A_LAT].format() + " " + \
                self.parameters.dels[wd.DEL_SPOT_A_LONG].format() + " " + \
                self.parameters.dels[wd.DEL_SPOT_A_RAD].format() + " " + \
                self.parameters.dels[wd.DEL_SPOT_A_TEMPF].format() + " " + \
                self.parameters.dels[wd.DEL_SPOT_B_LAT].format() + " " + \
                self.parameters.dels[wd.DEL_SPOT_B_LONG].format() + " " + \
                self.parameters.dels[wd.DEL_SPOT_B_RAD].format() + " " + \
                self.parameters.dels[wd.DEL_SPOT_B_TEMPF].format() + "\n"

        del2 = " " + self.parameters.dels[wd.DEL_A].format() + " " + \
                self.parameters.dels[wd.DEL_E].format() + " " + \
                self.parameters.dels[wd.DEL_PERR].format() + " " + \
                self.parameters.dels[wd.DEL_F1].format() + " " + \
                self.parameters.dels[wd.DEL_F2].format() + " " + \
                self.parameters.dels[wd.DEL_PSHIFT].format() + " " + \
                self.parameters.dels[wd.DEL_XINCL].format() + " " + \
                self.parameters.dels[wd.DEL_G1].format() + " " + \
                self.parameters.dels[wd.DEL_G2].format() + " " + \
                self.parameters.dels[wd.DEL_TAVH].format() + " " + \
                self.parameters.dels[wd.DEL_TAVC].format() + " " + "\n"

        del3 = " " + self.parameters.dels[wd.DEL_ALB1].format() + " " + \
                self.parameters.dels[wd.DEL_ALB2].format() + " " + \
                self.parameters.dels[wd.DEL_PHSV].format() + " " + \
                self.parameters.dels[wd.DEL_PCSV].format() + " " + \
                self.parameters.dels[wd.DEL_RM].format() + " " + \
                self.parameters.dels[wd.DEL_HLA].format() + " " + \
                self.parameters.dels[wd.DEL_CLA].format() + " " + \
                self.parameters.dels[wd.DEL_X1A].format() + " " + \
                self.parameters.dels[wd.DEL_X2A].format() + "\n"

        keeps = _format_keeps(self.parameters.keeps)

        line5 = self.parameters[wd.KSPA].format() + \
                self.parameters[wd.NSPA].format() + \
                self.parameters[wd.KSPB].format() + \
                self.parameters[wd.NSPB].format() + "\n"

        line6 = self.parameters[wd.IFVC1].format() + " " + \
                self.parameters[wd.IFVC2].format() + " " + \
                self.parameters[wd.NLC].format() + \
                self.parameters[wd.IFTIME].format() + \
                self.parameters[wd.KO].format() + \
                self.parameters[wd.KDISK].format() + \
                self.parameters[wd.ISYM].format() + \
                self.parameters[wd.NPPL].format() + \
                self.parameters[wd.IFDER].format() + \
                self.parameters[wd.IFLCIN].format() + \
                self.parameters[wd.IFOC].format() + "\n"

        line7 = self.parameters[wd.NREF].format() + " " + \
                self.parameters[wd.MREF].format() + " " + \
                self.parameters[wd.IFSMV1].format() + " " + \
                self.parameters[wd.IFSMV2].format() + " " + \
                self.parameters[wd.ICOR1].format() + " " + \
                self.parameters[wd.ICOR2].format() + " " + \
                self.parameters[wd.IF3B].format() + " " + \
                self.parameters[wd.LD1].format() + " " +  \
                self.parameters[wd.LD2].format() + " " +  \
                self.parameters[wd.KSPEV].format() + " " + \
                self.parameters[wd.KSPOT].format() + " " + \
                self.parameters[wd.NOMAX].format() + " " + \
                self.parameters[wd.IFCGS].format() + " " + \
                self.parameters[wd.MAGLITE].format() + " " + \
                self.parameters[wd.LINKEXT].format() + " " + \
                self.parameters[wd.DESEXTINC].format() + "\n"

        line8 = self.parameters[wd.JDPHS].format() + \
                self.parameters[wd.HJD0].format() + \
                self.parameters[wd.PZERO].format() + \
                self.parameters[wd.DPDT].format() + \
                self.parameters[wd.PSHIFT].format() + \
                self.parameters[wd.DELPH].format() + \
                self.parameters[wd.NGA].format() + "\n"

        line9 = self.parameters[wd.MODE].format() + \
                self.parameters[wd.IPB].format() + \
                self.parameters[wd.IFAT1].format() + \
                self.parameters[wd.IFAT2].format() + \
                self.parameters[wd.N1].format() + \
                self.parameters[wd.N2].format() + \
                self.parameters[wd.N1L].format() + \
                self.parameters[wd.N2L].format() + \
                self.parameters[wd.PERR].format() + \
                self.parameters[wd.DPERDT_DC].format() + \
                self.parameters[wd.THE].format() + \
                self.parameters[wd.VUNIT_DC].format() + "\n"

        line10 = self._format_eccentricity(self.parameters[wd.E]) + \
                 self.parameters[wd.A].format() + \
                 self.parameters[wd.F1].format() + \
                 self.parameters[wd.F2].format() + \
                 self.parameters[wd.VGA].format() + \
                 self.parameters[wd.XINCL].format() + \
                 self.parameters[wd.GR1].format() + \
                 self.parameters[wd.GR2].format() + \
                 self.parameters[wd.ABUNIN].format() + \
                 self.parameters[wd.FSPOT1].format() + \
                 self.parameters[wd.FSPOT2].format() + "\n"

        tavh_n = Parameter(wd.TAVH_N, self.parameters[wd.TAVH].get() / 10000.0)
        tavc_n = Parameter(wd.TAVC_N_DC, self.parameters[wd.TAVC].get() / 10000.0)

        line11 = tavh_n.format() + \
                 tavc_n.format() + \
                 self.parameters[wd.ALB1].format() + \
                 self.parameters[wd.ALB2].format() + \
                 self.parameters[wd.PHSV].format() + \
                 self.parameters[wd.PCSV].format() + \
                 self.parameters[wd.RM].format() + \
                 self.parameters[wd.XBOL1].format() + \
                 self.parameters[wd.XBOL2].format() + \
                 self.parameters[wd.YBOL1].format() + \
                 self.parameters[wd.YBOL2].format() + \
                 self.parameters[wd.DPCLOG_DC].format() + "\n"

        line12 = self.parameters[wd.A3B].format() + \
                 self.parameters[wd.P3B].format() + \
                 self.parameters[wd.XINCL3B].format() + \
                 self.parameters[wd.E3B].format() + \
                 self.parameters[wd.PERR3B].format() + \
                 self.parameters[wd.TC3B].format() + "\n"

        star1_spots, star2_spots = self._format_spots()

        vc1_dependent_line = _format_velocity_curve(self.parameters.velocity_curves[0])
        vc2_dependent_line = _format_velocity_curve(self.parameters.velocity_curves[1])

        lc_dependent_lines = ""
        lc_extra_dependent_lines = ""
        for lc_container in self.parameters.light_curves:
            info, extra = _format_light_curve(lc_container)
            lc_dependent_lines = lc_dependent_lines + info
            lc_extra_dependent_lines = lc_extra_dependent_lines + extra

        eclipse_line = ""
        if self.parameters.eclipse_timings is not None:
            eclipse_line = (" " * 82) + \
                           self.parameters.eclipse_timings[wd.ECLIPSE_SIGMA].format() + \
                           (" " * 34) + \
                           self.parameters.eclipse_timings[wd.ECLIPSE_KSD].format() + "\n"

        header = del1 + del2 + del3 + keeps + \
                 line5 + line6 + line7 + line8 + line9 + line10 + line11 + line12 + \
                 vc1_dependent_line + vc2_dependent_line + lc_dependent_lines + \
                 eclipse_line + lc_extra_dependent_lines + \
                 star1_spots + "300.00000\n" + star2_spots + "300.00000\n150.\n"

        footer = " 2\n"

        # this'll be the final character count,
        # we add observation line character counts below
        size = len(header) + len(footer)

        end_of_data_line_size = len(end_of_data_line)

        for vc in self.parameters.velocity_curves:
            if vc is not None:
                x, y, w = vc.data
                size = size + len(x) * observation_line_length + end_of_data_line_size

        for lc in self.parameters.light_curves:
            x, y, w = lc.data
            size = size + len(x) * observation_line_length + end_of_data_line_size

        if self.parameters.eclipse_timings is not None:
            x, y, z = self.parameters.eclipse_timings.data
            size = size + len(x) * observation_line_length + end_of_data_line_size

        # size is the character count of the final input.
        # we'll push the formatted strings here, in-memory.
        buffer = bytearray(size)

        position = _write_into_buffer(buffer, 0, header)

        for vc in self.parameters.velocity_curves:
            if vc is not None:
                x, y, w = vc.data
                position = _write_lc_vc_data_into_buffer(buffer, position, x, y, w)

        for lc in self.parameters.light_curves:
            x, y, w = lc.data
            position = _write_lc_vc_data_into_buffer(buffer, position, x, y, w)

        if self.parameters.eclipse_timings is not None:
            x, y, z = self.parameters.eclipse_timings.data
            position = _write_eclipse_data_into_buffer(buffer, position, x, y, z)

        position = _write_into_buffer(buffer, position, footer)

        if position != size:
            raise ValueError("DC input size mismatch: wrote " + str(position) +
                             " characters, expected " + str(size))

        self._input = buffer.decode("ascii") # back to string

        return self

    def read_extinction_values(self):
        extinction_values = self._read_table(self._get_output_path(),
                                 "band   Wave L    extinc      xunit      calib")
        return extinction_values


    def read_results(self, force_tidy_output=False):
        results = self._read_table(self._get_output_path(),
                                   "Input-Output in F Format",
                                   offset=3,
                                   splitmap=[5, 9, 28, 46, 65, 83],
                                   occurence=self.parameters.keeps[wd.KEEP_NITER].get(),
                                   tidy=force_tidy_output)
        return results

    def read_solution_stats(self):
        stats = self._read_table(self._get_output_path(),
                                 "   Mean residual for input values",
                                 occurence=self.parameters.keeps[wd.KEEP_NITER].get())
        return stats

    def read_curve_stats(self):
        curve_stats = self._read_table_from_back(self._get_output_path(),
                                                 "    Curve   No. of obs.        Std. dev.",
                                                 tidy=False)
        return curve_stats

    def read_component_dimensions(self):
        s1_dimensions = self._read_table_from_back(self._get_output_path(),
                                                   "  1   pole",
                                                   offset=0,
                                                   splitmap=[3, 10, 24, 38, 52, 66])

        s2_dimensions = self._read_table_from_back(self._get_output_path(),
                                                   "  2   pole",
                                                   offset=0,
                                                   splitmap=[3, 10, 24, 38, 52, 66])

        return [s1_dimensions, s2_dimensions]

    def read_unweighted_observations(self, split_by_observation=False):
        results = self.read_results()
        column_limit = 20
        base_columns = 4
        if self.parameters[wd.JDPHS].get() == 1:
            column_limit = 23
            base_columns = 5
        current_columns = len(results) + base_columns

        if current_columns > column_limit:
            # dc output is wrapped. we don't know how many lines.
            # first, we read the table and separate each printed line by whitespace.
            # then we flatten the table, making a single list containing each element.
            # after that, we pick current_columns elements, put them in a list, and
            # put that list into the table until the flattened list is exhausted.

            oc_table = self._read_table(self._get_output_path(), "Unweighted Observational Equations", offset=3,
                                        tidy=False)

            all_values = []
            for line in oc_table:
                all_values.extend(line)

            table = []
            current_idx = 0
            max_idx = len(all_values)

            if max_idx % current_columns != 0:
                raise ValueError("Unweighted Observational Equations table has " + str(max_idx) +
                                 " values, which can't be divided into rows of " + str(current_columns) + " columns")

            while current_idx < max_idx:
                row = []
                column = 0
                while column < current_columns:
                    idx = current_idx + column
                    row.append(all_values[idx])
                    column = column + 1
                table.append(row)
                current_idx = current_idx + current_columns

            oc_table = self._tidy_table(table)

        else:
            oc_table = self._read_table(self._get_output_path(), "Unweighted Observational Equations", offset=3)

        if split_by_observation:
            obs_table = []
            split_table = []
            limit = 0
            if self.parameters.velocity_curves[0] is not None:
                vc1_len = len(self.parameters.velocity_curves[0].data[0])
                split_table.append([limit, limit + vc1_len])
                limit = limit + vc1_len #+ 1
            if self.parameters.velocity_curves[1] is not None:
                vc2_len = len(self.parameters.velocity_curves[1].data[0])
                split_table.append([limit, limit + vc2_len])
                limit = limit + vc2_len #+ 1
            for lc in self.parameters.light_curves:
                lc_len = len(lc.data[0])
                split_table.append([limit, limit + lc_len])
                limit = limit + lc_len #+ 1
            for split in split_table:
                temp_table = []
                for column in oc_table:
                    temp_table.append(column[split[0]:split[1]])
                obs_table.append(temp_table)
            return obs_table
        else:
            return oc_table

    def update_from_results(self):
        def _get_adjusted_spot(star_definition, spot_definition):
            star = self.parameters[star_definition].get()
            number = self.parameters[spot_definition].get()

            spots = []
            if star == 1:
                spots = self.parameters.star1_spots
            elif star == 2:
                spots = self.parameters.star2_spots

            if number < 1 or number > len(spots):
                raise ValueError("Adjusted spot does not exist, star: " + str(star) + ", spot: " + str(number))

            return spots[number - 1]

        def _get_adjusted_parameter(keep, curve):
            if keep in wd_constants.DC_KEEPS_SYSTEM_DICT:
                container = self.parameters
                definition = wd_constants.DC_KEEPS_SYSTEM_DICT[keep]

            elif keep in wd_constants.DC_KEEPS_SPOT_A_DICT:
                container = _get_adjusted_spot(wd.KSPA, wd.NSPA)
                definition = wd_constants.DC_KEEPS_SPOT_A_DICT[keep]

            elif keep in wd_constants.DC_KEEPS_SPOT_B_DICT:
                container = _get_adjusted_spot(wd.KSPB, wd.NSPB)
                definition = wd_constants.DC_KEEPS_SPOT_B_DICT[keep]

            else:
                light_curves = self.parameters.light_curves

                # curve numbers start from 1 and only count light curves
                if curve < 1 or curve > len(light_curves):
                    raise ValueError("Light curve does not exist: " + str(curve))

                container = light_curves[curve - 1]
                definition = wd_constants.DC_KEEPS_LIGHT_CURVE_DICT[keep]

            return container[definition]

        results = self.read_results()
        if len(results) == 0:
            raise ValueError("Can't update parameters, no results found in:\n" + self._get_output_path())

        updates = []
        for result in results:
            keep_id = result[0]
            curve = int(result[1])
            value = result[4]

            keep = wd_constants.DC_KEEPS_ID_DEFINITION_DICT[keep_id]

            # failed solutions have nan's, and values that overflow their column are not numbers
            is_valid = isinstance(value, float) and math.isfinite(value)
            if not is_valid:
                raise ValueError("Can't update parameters, invalid result for " + keep.name + ": " + repr(value))

            if keep in (wd.KEEP_TAVH, wd.KEEP_TAVC):
                value = value * 10000.0  # dc works with temperatures divided by 10000

            parameter = _get_adjusted_parameter(keep, curve)
            updates.append([parameter, value])

        for parameter, value in updates:
            parameter.set(value)

        return self
