from dsp_functions import (
    add_signals,
    subtract_signals,
    multiply_signal_by_const,
    shift_signal,
    reverse_signal,
    quantize_signal,
    quantize_signal_with_intervals
)

import importlib.util
from pathlib import Path

from DSP_Task_TEST_functions import (
    ReadSignalFile,
    AddSignalSamplesAreEqual,
    SubSignalSamplesAreEqual,
    MultiplySignalByConst,
    ShiftSignalByConst,
    Folding
)


def load_quantization_test(test_path):
    spec = importlib.util.spec_from_file_location(
        "quantization_test",
        test_path
    )
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load quantization test: {test_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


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


# ============================================================
# TEST QUANTIZATION
# ============================================================

quantization_root = Path(__file__).parent / "quantization tests"
quantization_test1 = load_quantization_test(
    quantization_root / "Test 1" / "QuanTest1.py"
)
quantization_test2 = load_quantization_test(
    quantization_root / "Test 2" / "QuanTest2.py"
)

quantization_input1 = ReadSignalFile(
    str(quantization_root / "Test 1" / "Quan1_input.txt")
)
quantized1, _error1, encoded1 = quantize_signal(
    quantization_input1,
    2 ** 3
)
quantization_test1.QuantizationTest1(
    str(quantization_root / "Test 1" / "Quan1_Out.txt"),
    encoded1,
    quantized1[1]
)

quantization_input2 = ReadSignalFile(
    str(quantization_root / "Test 2" / "Quan2_input.txt")
)
intervals2, encoded2, quantized2, error2 = (
    quantize_signal_with_intervals(quantization_input2, 4)
)
quantization_test2.QuantizationTest2(
    str(quantization_root / "Test 2" / "Quan2_Out.txt"),
    intervals2,
    encoded2,
    quantized2[1],
    error2[1]
)