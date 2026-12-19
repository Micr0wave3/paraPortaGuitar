"""paraPortaGuitar: one-channel USB-C guitar interface.
XMOS XU316 (QF60A, 1.8 V I/O, USB Audio 2.0) + TI TAC5212 codec, bus powered.
Single source of truth: parts, footprints, LCSC numbers and pin -> net maps.
The XMOS core (power, clock, flash, debug header) follows the microDAC Zver Edition rev 3.2."""

PROJECT = "paraportaguitar"
TITLE = "paraPortaGuitar - USB-C guitar interface"
REV = "1.0"
DATE = "2026-12-18"
GND = "GND"
LIB = PROJECT

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
C1206 = "Capacitor_SMD:C_1206_3216Metric"
L0603 = "Inductor_SMD:L_0603_1608Metric"
LED0603 = "LED_SMD:LED_0603_1608Metric"
SOT23_5 = "Package_TO_SOT_SMD:SOT-23-5"

# commodity parts: value -> (LCSC, manufacturer part)
RES = {"5.1k": ("C23186", "UNI-ROYAL 0603WAF5101T5E"), "200k": ("C2907009", "FOJAN FRC0603F2003TS"),
       "100k": ("C25803", "UNI-ROYAL 0603WAF1003T5E"), "680": ("C88607", "FH RS-03K6800FT"),
       "1M": ("C22935", "UNI-ROYAL 0603WAF1004T5E"), "10k": ("C98220", "YAGEO RC0603FR-0710KL"),
       "33": ("C23140", "UNI-ROYAL 0603WAF330JT5E"), "4.7k": ("C23162", "UNI-ROYAL 0603WAF4701T5E"),
       "1k": ("C21190", "UNI-ROYAL 0603WAF1001T5E"), "82k": ("C310289", "FH RS-03K8202FT"),
       "47k": ("C25819", "UNI-ROYAL 0603WAF4702T5E"), "2.2k": ("C4190", "UNI-ROYAL 0603WAF2201T5E")}
CAP = {"10uF/0805": ("C15850", "Samsung CL21A106KAYNNNE 25 V X5R"),
       "22uF/0805": ("C45783", "Samsung CL21A226MAQNNNE 25 V X5R"),
       "10uF": ("C96446", "Samsung CL10A106MA8NRNC 25 V X5R"),
       "4.7uF": ("C69335", "Samsung CL10A475KA8NQNC 25 V X5R"),
       "2.2uF": ("C23630", "Samsung CL10A225KO8NNNC 16 V X5R"),
       "1uF": ("C128624", "YAGEO CC0603KRX5R9BB105 50 V X5R"),
       "100nF": ("C1591", "Samsung CL10B104KB8NNNC 50 V X7R"),
       "10nF": ("C57112", "FH 0603B103K500NT 50 V X7R"),
       "100pF": ("C14858", "Samsung CL10C101JB8NNNC 50 V C0G"),
       "22pF": ("C1653", "Samsung CL10C220JB8NNNC 50 V C0G"),
       "100nF/C0G": ("C97946", "Murata GRM31C5C1H104JA01L 50 V C0G")}

PARTS = []


def P(ref, lib, value, fp, nets, lcsc="", mpn="", desc="", block=""):
    PARTS.append(dict(ref=ref, lib=lib, value=value, fp=fp, nets=nets, lcsc=lcsc, mpn=mpn, desc=desc, block=block))


def two(a, b):
    return {"1": a, "2": b}


def R(ref, value, a, b, desc="", block=""):
    lcsc, mpn = RES[value]
    P(ref, "Device:R", value, R0603, two(a, b), lcsc, mpn, desc, block)


def C(ref, value, a, b=GND, desc="", block=""):
    key = value
    fp = C0603
    if value.endswith("/0805"):
        fp, value = C0805, value[:-5]
    elif value.endswith("/C0G"):
        fp, value = C1206, value[:-4]
    lcsc, mpn = CAP[key]
    P(ref, "Device:C", value, fp, two(a, b), lcsc, mpn, desc, block)


def FB(ref, a, b, desc, block):
    P(ref, "Device:FerriteBead_Small", "600R@100MHz", L0603, two(a, b), "C85833", "Murata BLM18KG601SN1D",
      desc, block)


def ESD(ref, net, desc, block):
    P(ref, "Device:D_TVS", "PESD5V0S1BA", "Diode_SMD:D_SOD-323", two(net, GND), "C19224",
      "Nexperia PESD5V0S1BA,115", desc, block)


# =============================================================== USB-C to the phone
B = "usb"
P("J1", "Connector:USB_C_Receptacle_USB2.0_16P", "USB_C_Receptacle",
  "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
  {"A1": GND, "A12": GND, "B1": GND, "B12": GND, "SH": GND,
   "A4": "VBUS", "A9": "VBUS", "B4": "VBUS", "B9": "VBUS",
   "A5": "CC1", "B5": "CC2", "A6": "USB_DP", "B6": "USB_DP", "A7": "USB_DM", "B7": "USB_DM",
   "A8": None, "B8": None},
  "C165948", "Korean Hroparts TYPE-C-31-M-12", "USB-C receptacle to the phone, USB 2.0 high speed", B)
R("R1", "5.1k", "CC1", GND, "CC1 Rd: the board is a USB-C sink", B)
R("R2", "5.1k", "CC2", GND, "CC2 Rd", B)
P("U1", "Power_Protection:USBLC6-2SC6", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6",
  {"1": "USB_DP", "6": "USB_DP", "3": "USB_DM", "4": "USB_DM", "2": GND, "5": "VBUS"},
  "C7519", "ST USBLC6-2SC6", "USB 2.0 high-speed ESD protection", B)
P("D1", "Device:D_Zener", "SMF5.0A", "Diode_SMD:D_SOD-123F", {"1": "VBUS", "2": GND},
  "C151296", "Littelfuse SMF5.0A", "VBUS surge / ESD clamp", B)
FB("FB1", "VBUS", "+5V", "5 V input filter", B)
C("C1", "10uF/0805", "+5V", GND, "5 V bulk", B)

# =============================================================== Power (XMOS core supplies as on the microDAC)
B = "pwr"
P("U2", "Regulator_Switching:TLV62569DBV", "TLV62569DBV", SOT23_5,
  {"1": "+5V", "2": GND, "3": "SW_1V8", "4": "+5V", "5": "FB_1V8"},
  "C141836", "TI TLV62569DBVR", "Buck 5 V -> 1.8 V digital (XU316 I/O, flash, codec IOVDD, expander)", B)
P("L1", "Device:L", "2.2uH", "Inductor_SMD:L_1008_2520Metric", two("SW_1V8", "+1V8_D"),
  "C237482", "Murata DFE252012PD-2R2M=P2", "Buck inductor", B)
R("R3", "200k", "+1V8_D", "FB_1V8", "1.8 V divider top (0.6 V reference)", B)
R("R4", "100k", "FB_1V8", GND, "1.8 V divider bottom", B)
C("C2", "10uF", "+5V", GND, "1.8 V buck input", B)
C("C3", "22uF/0805", "+1V8_D", GND, "1.8 V buck output", B)
P("U3", "Regulator_Switching:TLV62569DBV", "TLV62569DBV", SOT23_5,
  {"1": "+1V8_D", "2": GND, "3": "SW_0V9", "4": "+5V", "5": "FB_0V9"},
  "C141836", "TI TLV62569DBVR", "Buck 5 V -> 0.9 V XU316 core, enabled by 1.8 V", B)
P("L2", "Device:L", "2.2uH", "Inductor_SMD:L_1008_2520Metric", two("SW_0V9", "+0V9"),
  "C237482", "Murata DFE252012PD-2R2M=P2", "Buck inductor", B)
R("R5", "100k", "+0V9", "FB_0V9", "0.9 V divider top", B)
R("R6", "200k", "FB_0V9", GND, "0.9 V divider bottom", B)
C("C4", "10uF", "+5V", GND, "0.9 V buck input", B)
C("C5", "22uF/0805", "+0V9", GND, "0.9 V buck output", B)
P("U4", "Regulator_Linear:TLV75533PDBV", "TLV75533PDBV", SOT23_5,
  {"1": "+5V", "2": GND, "3": "+5V", "4": None, "5": "+3V3_USB"},
  "C404027", "TI TLV75533PDBVR", "LDO 3.3 V for the XU316 USB PHY", B)
C("C6", "1uF", "+5V", GND, "LDO input", B)
C("C7", "1uF", "+3V3_USB", GND, "LDO output", B)


def lownoise_ldo(ref, value, lcsc, out, cin, cout, desc):
    # TPS7A20: 7 uVrms, 95 dB PSRR at 1 kHz, EN tied to IN; same pinout as the TLV755xx symbol
    sym = "Regulator_Linear:TLV75533PDBV" if value.endswith("33PDBV") else "Regulator_Linear:TLV75518PDBV"
    P(ref, sym, value, SOT23_5, {"1": "+5V", "2": GND, "3": "+5V", "4": None, "5": out},
      lcsc, "TI " + value + "R", desc, "ana")
    C(cin, "4.7uF", "+5V", GND, "LDO input", "ana")
    C(cout, "10uF/0805", out, GND, "LDO output, low ESR", "ana")


lownoise_ldo("U5", "TPS7A2018PDBV", "C963430", "+1V8_CLK", "C8", "C9", "Low-noise 1.8 V: audio oscillators")
lownoise_ldo("U6", "TPS7A2033PDBV", "C2862740", "+3V3_A", "C10", "C11", "Low-noise 3.3 V: codec AVDD")
# op-amp supply: filtered 5 V (the input stage needs more than 3.3 V of input range)
R("R7", "33", "+5V", "+5V_OP", "Op-amp supply filter (with C12: 220 Hz)", "ana")
C("C12", "22uF/0805", "+5V_OP", GND, "Op-amp supply filter", "ana")

# =============================================================== XMOS XU316
B = "xmos"
U9 = {
    "4": "+0V9", "12": "+0V9", "19": "+0V9", "27": "+0V9", "34": "+0V9", "42": "+0V9", "49": "+0V9",
    "57": "+0V9", "61": "+0V9", "62": "+0V9", "63": "+0V9", "64": "+0V9", "65": GND,
    "8": "+1V8_D", "38": "+1V8_D", "52": "+1V8_D", "17": "+1V8_D", "26": "+1V8_D", "31": "+1V8_D",
    "22": "PLL_AVDD", "30": "+3V3_USB",
    "15": "XOUT", "16": "XIN", "21": "RST_N", "18": "TDI", "20": "TDO", "23": "TMS", "24": "TCK", "25": None,
    "28": "USB_DM", "29": "USB_DP",
    # QSPI boot flash (tile 0)
    "3": "QSPI_CS", "5": "QSPI_CLK", "59": "QSPI_IO0", "1": "QSPI_IO1", "60": "QSPI_IO2", "2": "QSPI_IO3",
    # MCLK into both tiles (X0D11, X1D11)
    "7": "MCLK_X", "14": "MCLK_X",
    # I2S to/from the codec (tile 1): data out X1D00, LRCK X1D01, BCLK X1D10, data in X1D34 (1K)
    "9": "I2S_DOUT_X", "10": "I2S_LRCK_X", "13": "I2S_BCLK_X", "53": "I2S_DIN_X",
    # oscillator enables: X1D22 (1G) 48 kHz family, X1D13 (1F) 44.1 kHz family
    "39": "OSC_EN_48", "32": "OSC_EN_44",
    # I2C (tile 0): SCL X0D37 (1N), SDA X0D38 (1O)
    "44": "I2C_SCL", "45": "I2C_SDA",
    # knobs on port 8D (tile 0): bit 0 X0D36, bits 3-7 X0D39-X0D43 (bits 1, 2 are the I2C pins)
    "43": "ENC_GAIN_A", "47": "ENC_GAIN_B", "46": "ENC_GAIN_SW",
    "50": "ENC_VOL_A", "48": "ENC_VOL_B", "51": "ENC_VOL_SW",
    # xSCOPE link to the debug header
    "33": "XL_DN1", "35": "XL_DN0", "36": "XL_UP0_X", "37": "XL_UP1_X",
    # unused
    "6": None, "11": None, "40": None, "41": None, "54": None, "55": None, "56": None, "58": None,
}
P("U9", LIB + ":XU316-1024-QF60A", "XU316-1024-QF60A-C24", LIB + ":XMOS_QFN-60_7x7mm_P0.4mm_5EP", U9,
  "", "XMOS XU316-1024-QF60A-C24", "xcore.ai USB 2.0 HS audio processor, 1.8 V I/O (DigiKey)", B)
P("Y1", "Device:Crystal_GND24", "24MHz", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
  {"1": "XTAL_D", "2": GND, "3": "XIN", "4": GND},
  "C70590", "YXC X322524MOB4SI", "24 MHz, 12 pF load, 10 ppm", B)
R("R8", "680", "XOUT", "XTAL_D", "Crystal drive limit", B)
R("R9", "1M", "XIN", "XOUT", "Crystal feedback", B)
C("C13", "22pF", "XTAL_D", GND, "Crystal load", B)
C("C14", "22pF", "XIN", GND, "Crystal load", B)
FB("FB2", "+0V9", "PLL_AVDD", "PLL_AVDD filter (XMOS recommended)", B)
C("C15", "1uF", "PLL_AVDD", GND, "PLL_AVDD filter", B)
for i in range(8):
    C("C%d" % (16 + i), "100nF", "+0V9", GND, "XU316 VDD decoupling", B)
C("C24", "10uF", "+0V9", GND, "XU316 VDD bulk", B)
for i in range(5):
    C("C%d" % (25 + i), "100nF", "+1V8_D", GND, "XU316 VDDIO decoupling", B)
C("C30", "1uF", "+1V8_D", GND, "XU316 USB_VDD18", B)
C("C31", "100nF", "+3V3_USB", GND, "XU316 USB_VDD33", B)
C("C32", "10uF", "+1V8_D", GND, "1.8 V bulk at the XU316", B)
R("R10", "10k", "RST_N", "+1V8_D", "Reset pull-up", B)
C("C33", "100nF", "RST_N", GND, "Reset delay", B)
P("U10", "Memory_Flash:W25Q32JVSS", "W25Q32JWSSIQ", LIB + ":SOIC-8_5.23x5.23mm_P1.27mm",
  {"1": "QSPI_CS", "2": "QSPI_IO1", "3": "QSPI_IO2", "4": GND, "5": "QSPI_IO0", "6": "QSPI_CLK",
   "7": "QSPI_IO3", "8": "+1V8_D"},
  "C2456252", "Winbond W25Q32JWSSIQ (1.8 V)", "32 Mbit QSPI boot flash, 1.8 V version", B)
R("R11", "10k", "QSPI_CS", "+1V8_D", "Flash CS pull-up", B)
C("C34", "100nF", "+1V8_D", GND, "Flash decoupling", B)
P("J3", "Connector_Generic:Conn_02x10_Odd_Even", "xSYS2 (XTAG)",
  "Connector_PinHeader_1.27mm:PinHeader_2x10_P1.27mm_Vertical_SMD",
  {"1": "+1V8_D", "2": "TMS", "3": GND, "4": "TCK", "5": GND, "6": "TDO", "7": GND, "8": "TDI",
   "9": GND, "10": "RST_N", "11": "+1V8_D", "12": "XL_DN1", "13": GND, "14": "XL_DN0",
   "15": GND, "16": "XL_UP0", "17": GND, "18": "XL_UP1", "19": GND, "20": None},
  "C41376042", "hanxia HX PZ1.27-2x10P TP", "XMOS XTAG 4 programming / xSCOPE (xSYS2 pinout)", B)
R("R12", "33", "XL_UP0_X", "XL_UP0", "xSCOPE link series", B)
R("R13", "33", "XL_UP1_X", "XL_UP1", "xSCOPE link series", B)
R("R14", "4.7k", "I2C_SCL", "+1V8_D", "I2C pull-up", B)
R("R15", "4.7k", "I2C_SDA", "+1V8_D", "I2C pull-up", B)
R("R16", "33", "I2S_DOUT_X", "CODEC_DIN", "I2S playback data series termination", B)
R("R17", "33", "I2S_LRCK_X", "CODEC_FSYNC", "I2S frame clock series termination", B)
R("R18", "33", "I2S_BCLK_X", "CODEC_BCLK", "I2S bit clock series termination", B)
R("R19", "33", "CODEC_DOUT", "I2S_DIN_X", "I2S record data series termination (at the codec)", B)

# =============================================================== Audio clocks
# Two tri-state oscillators wired together: the firmware turns one off before it turns the other on.
B = "clk"
P("X1", "Oscillator:SG-210STF", "24.576MHz", "Oscillator:Oscillator_SMD_SeikoEpson_SG210-4Pin_2.5x2.0mm",
  {"1": "OSC_EN_48", "2": GND, "3": "OSC_48", "4": "+1V8_CLK"},
  "C5452664", "SCTF SX2M24.576M20F30TNN", "Audio oscillator 24.576 MHz (48 kHz family), output enable", B)
P("X2", "Oscillator:SG-210STF", "22.5792MHz", "Oscillator:Oscillator_SMD_SeikoEpson_SG210-4Pin_2.5x2.0mm",
  {"1": "OSC_EN_44", "2": GND, "3": "OSC_44", "4": "+1V8_CLK"},
  "C5452663", "SCTF SX2M22.5792M20F30TNN", "Audio oscillator 22.5792 MHz (44.1 kHz family), output enable", B)
R("R20", "33", "OSC_48", "MCLK_X", "MCLK series, 48 kHz family", B)
R("R21", "33", "OSC_44", "MCLK_X", "MCLK series, 44.1 kHz family", B)
R("R22", "100k", "MCLK_X", GND, "Defined MCLK level while both outputs are off", B)
R("R23", "100k", "OSC_EN_48", GND, "Oscillator off until the XU316 enables it", B)
R("R24", "100k", "OSC_EN_44", GND, "Oscillator off until the XU316 enables it", B)
C("C35", "100nF", "+1V8_CLK", GND, "Oscillator decoupling", B)
C("C36", "100nF", "+1V8_CLK", GND, "Oscillator decoupling", B)

# =============================================================== Codec
B = "codec"
U7 = {"1": "CODEC_DREG", "2": "CODEC_BCLK", "3": "CODEC_FSYNC", "4": "CODEC_DOUT", "5": "CODEC_DIN",
      "6": "+1V8_D", "7": "I2C_SCL", "8": "I2C_SDA", "9": None, "10": None, "11": None, "12": GND,
      "13": GND, "14": None, "15": "ADC_INP", "16": "ADC_INM", "17": None, "18": None,
      "19": "HP_COM", "20": "HP_L", "21": "HP_R", "22": "HP_SENSE", "23": "+3V3_A", "24": "CODEC_VREF",
      "A1": GND, "A2": GND, "A3": GND, "A4": GND, "25": GND}
P("U7", LIB + ":TAC5212", "TAC5212", LIB + ":TI_RGE0024R_VQFN-24_4x4mm_P0.5mm", U7,
  "C44853694", "TI TAC5212IRGER",
  "Stereo codec: 119 dB ADC, 120 dB DAC, 62.5 mW headphone driver, I2C 0x50 (ADDR = GND)", B)
C("C37", "10uF", "+3V3_A", GND, "AVDD", B)
C("C38", "100nF", "+3V3_A", GND, "AVDD", B)
C("C39", "1uF", "CODEC_VREF", GND, "VREF filter (datasheet minimum 1 uF)", B)
C("C40", "10uF", "CODEC_DREG", GND, "DREG (internal digital regulator)", B)
C("C41", "100nF", "CODEC_DREG", GND, "DREG", B)
C("C42", "10uF", "+1V8_D", GND, "IOVDD", B)
C("C43", "100nF", "+1V8_D", GND, "IOVDD", B)

# =============================================================== Guitar input
# Tip -> 1k -> 100 pF / ESD -> 100 nF C0G -> 1 MOhm to VBIAS -> OPA2376 buffer (leg +)
# -> unity inverter (leg -) -> AC-coupled differential into IN1P / IN1M (2 Vrms full scale).
B = "input"
P("J5", "Connector_Audio:NMJ6HCD2", "NMJ6HCD2", "Connector_Audio:Jack_6.35mm_Neutrik_NMJ6HCD2_Horizontal",
  {"T": "GTR_TIP", "TN": GND, "R": GND, "RN": None, "S": GND, "SN": None},
  "C368502", "Neutrik NMJ6HCD2",
  "6.35 mm guitar input, switched: the tip is grounded while nothing is plugged in", B)
R("R25", "1k", "GTR_TIP", "GTR_IN", "Input series resistor (ESD, RF)", B)
C("C44", "100pF", "GTR_IN", GND, "RF filter", B)
ESD("D2", "GTR_IN", "Guitar input ESD", B)
C("C45", "100nF/C0G", "GTR_IN", "GTR_AC", "Input coupling, C0G (no voltage coefficient)", B)
R("R26", "1M", "GTR_AC", "VBIAS", "Input bias: sets the 1 MOhm input impedance", B)
P("U8", LIB + ":OPA2376", "OPA2376AIDR", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
  {"1": "BUF_OUT", "2": "BUF_OUT", "3": "GTR_AC", "4": GND, "5": "VBIAS", "6": "INV_N",
   "7": "INV_OUT", "8": "+5V_OP"},
  "C46316", "TI OPA2376AIDR", "Dual CMOS op-amp, 7.5 nV/rtHz, 2 fA/rtHz: buffer (A) and inverter (B)", B)
R("R27", "10k", "BUF_OUT", "INV_N", "Inverter input", B)
R("R28", "10k", "INV_OUT", "INV_N", "Inverter feedback (gain -1)", B)
C("C46", "22pF", "INV_OUT", "INV_N", "Inverter feedback, rolls off above 700 kHz", B)
C("C47", "100nF", "+5V_OP", GND, "Op-amp decoupling", B)
R("R29", "82k", "+5V_OP", "VBIAS", "Bias divider top: VBIAS = 1.82 V", B)
R("R30", "47k", "VBIAS", GND, "Bias divider bottom", B)
C("C48", "10uF", "VBIAS", GND, "Bias filter", B)
C("C49", "2.2uF", "BUF_OUT", "ADC_INP", "AC coupling to IN1P (with the codec set to 5 kOhm: 14.5 Hz)", B)
C("C50", "2.2uF", "INV_OUT", "ADC_INM", "AC coupling to IN1M", B)

# =============================================================== Headphones
# Pseudo-differential, capacitor-free: OUT1P left, OUT2P right, OUT1M drives the common (VCOM),
# OUT2M senses the common at the jack through the net tie NT1.
B = "phones"
P("J2", "Connector_Audio:AudioJack4_SwitchTR1", "3.5mm TRRS", "Connector_Audio:Jack_3.5mm_PJ31060-I_Horizontal",
  {"T": "HP_L", "TN": None, "R1": "HP_R", "R1N": None, "R2": "HP_COM", "S": "HP_COM"},
  "C2939583", "HOOYA PJ-31060", "3.5 mm headphone jack (sleeve and ring 2 at the common, not ground)", B)
P("NT1", "Device:NetTie_2", "NetTie", "NetTie:NetTie-2_SMD_Pad0.5mm", two("HP_SENSE", "HP_COM"),
  "", "", "Common-mode sense taken at the jack", B)
ESD("D3", "HP_L", "Left output ESD", B)
ESD("D4", "HP_R", "Right output ESD", B)
ESD("D5", "HP_COM", "Common ESD", B)

# =============================================================== Knobs
B = "ctrl"
for sw, name, what in (("SW1", "GAIN", "Gain knob (push: direct monitoring)"),
                       ("SW2", "VOL", "Volume knob (push: mute)")):
    P(sw, "Device:RotaryEncoder_Switch_MP", "EC11E18244A5",
      "Rotary_Encoder:RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm",
      {"A": "ENC_%s_A" % name, "B": "ENC_%s_B" % name, "C": GND, "S1": "ENC_%s_SW" % name, "S2": GND, "MP": GND},
      "C255515", "Alps EC11E18244A5", what + ", 18 pulses / 36 detents, push switch", B)
n = 31
for name in ("GAIN", "VOL"):
    for sig in ("A", "B", "SW"):
        net = "ENC_%s_%s" % (name, sig)
        R("R%d" % n, "10k", net, "+1V8_D", "Knob pull-up", B)
        C("C%d" % (n + 20), "10nF", net, GND, "Knob debounce (0.1 ms)", B)
        n += 1

# =============================================================== LEDs (TCA6408A at 0x20)
B = "led"
P("U11", "Interface_Expansion:TCA6408APW", "TCA6408APWR", "Package_SO:TSSOP-16_4.4x5mm_P0.65mm",
  {"1": "+1V8_D", "2": GND, "3": "EXP_RST_N", "4": "LED_M1", "5": "LED_M2", "6": "LED_M3", "7": "LED_M4",
   "8": GND, "9": "LED_M5", "10": "LED_M6", "11": "LED_MON", "12": "LED_USB", "13": None,
   "14": "I2C_SCL", "15": "I2C_SDA", "16": "+5V"},
  "C206177", "TI TCA6408APWR", "I2C I/O expander, 1.8 V bus side, 5 V LED side", B)
R("R37", "10k", "EXP_RST_N", "+1V8_D", "Expander reset pull-up", B)
C("C57", "100nF", "+1V8_D", GND, "Expander VCCI", B)
C("C58", "100nF", "+5V", GND, "Expander VCCP", B)
LEDS = [("LED_M1", "green", "Meter -36 dBFS"), ("LED_M2", "green", "Meter -24 dBFS"),
        ("LED_M3", "green", "Meter -18 dBFS"), ("LED_M4", "yellow", "Meter -12 dBFS"),
        ("LED_M5", "yellow", "Meter -6 dBFS"), ("LED_M6", "red", "Meter -1 dBFS (clip)"),
        ("LED_MON", "blue", "Direct monitoring on"), ("LED_USB", "green", "USB streaming")]
COLOUR = {"green": ("LTST-C191KGKT", "C125098", "Lite-On LTST-C191KGKT"),
          "yellow": ("LTST-C191KSKT", "C125100", "Lite-On LTST-C191KSKT"),
          "red": ("LTST-C191KRKT", "C125099", "Lite-On LTST-C191KRKT"),
          "blue": ("XL-1608UBC-04", "C965807", "XINGLIGHT XL-1608UBC-04")}
for i, (net, col, what) in enumerate(LEDS):
    val, lcsc, mpn = COLOUR[col]
    P("D%d" % (6 + i), "Device:LED", val, LED0603, {"1": net, "2": net + "_A"}, lcsc, mpn, what + ", " + col, B)
    R("R%d" % (38 + i), "2.2k", net + "_A", "+5V", "LED current, about 1.4 mA", B)

# =============================================================== Mechanical
for i in range(1, 5):
    P("H%d" % i, "Mechanical:MountingHole", "M2", "MountingHole:MountingHole_2.2mm_M2", {}, block="mech")

BY_REF = {p["ref"]: p for p in PARTS}

# net classes (KiCad project) and the track half-widths the router uses for them
CLASSES = {
    "Power": ["VBUS", "+5V", "+5V_OP", "+1V8_D", "+3V3_USB", "+3V3_A", "+1V8_CLK", "SW_1V8", "PLL_AVDD", "CODEC_DREG"],
    "Core": ["+0V9", "SW_0V9"],
    "Audio": ["GTR_*", "BUF_OUT", "INV_*", "ADC_*", "VBIAS", "HP_*", "CODEC_VREF"],
    "USB": ["USB_DP", "USB_DM", "CC1", "CC2"],
    "Clock": ["MCLK_X", "OSC_48", "OSC_44"],
}
# track half-widths per net class (mm). 0.3 mm power and core tracks still reach the XU316's 0.4 mm pitch
# pads with 0.127 mm clearance; gen_sch writes them into the project's net classes for the router
HALF_WIDTH = {"Power": 0.15, "Core": 0.15, "Audio": 0.1, "USB": 0.1, "Clock": 0.075, "GND": 0.15, "Default": 0.075}


def net_class(net):
    if net == GND:
        return "GND"
    for c, pats in CLASSES.items():
        if any(net == p or (p.endswith("*") and net.startswith(p[:-1])) for p in pats):
            return c
    return "Default"


def netmap():
    m = {}
    for p in PARTS:
        for pin, net in p["nets"].items():
            if net:
                m.setdefault(net, []).append((p["ref"], pin))
    return m


if __name__ == "__main__":
    for net, pins in sorted(netmap().items()):
        print("%-14s %s" % (net, " ".join("%s.%s" % rp for rp in pins)))
