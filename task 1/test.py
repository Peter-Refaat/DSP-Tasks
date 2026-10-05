from dsp_functions import (
    add_signals,
    subtract_signals,
    multiply_signal_by_const,
    shift_signal,
    reverse_signal
)

from DSP_Task_TEST_functions import (
    ReadSignalFile,
    AddSignalSamplesAreEqual,
    SubSignalSamplesAreEqual,
    MultiplySignalByConst,
    ShiftSignalByConst,
    Folding
)


# ============================================================
# LOAD INPUT SIGNALS
# ============================================================

signal1 = ReadSignalFile("./Signal1.txt")
signal2 = ReadSignalFile("./Signal2.txt")


# ============================================================
# TEST ADDITION
# ============================================================

result = add_signals([
    signal1,
    signal2
])

AddSignalSamplesAreEqual(
    "Signal1.txt",
    "Signal2.txt",
    result[0],
    result[1]
)


# ============================================================
# TEST SUBTRACTION
# ============================================================

result = subtract_signals(
    signal1,
    signal2
)

SubSignalSamplesAreEqual(
    "Signal1.txt",
    "Signal2.txt",
    result[0],
    result[1]
)


# ============================================================
# TEST MULTIPLICATION
# ============================================================

result = multiply_signal_by_const(
    signal1,
    5
)

MultiplySignalByConst(
    5,
    result[0],
    result[1]
)


# ============================================================
# TEST ADVANCE
# ============================================================

result = shift_signal(
    signal1,
    3
)

ShiftSignalByConst(
    3,
    result[0],
    result[1]
)


# ============================================================
# TEST DELAY
# ============================================================

result = shift_signal(
    signal1,
    -3
)

ShiftSignalByConst(
    -3,
    result[0],
    result[1]
)


# ============================================================
# TEST FOLDING
# ============================================================

result = reverse_signal(
    signal1
)

Folding(
    result[0],
    result[1]
)