from dsp_functions import (
    add_signals,
    subtract_signals,
    multiply_signal_by_const,
    shift_signal,
    reverse_signal,
    moving_average,
    first_derivative,
    second_derivative,
    convolute,
    quantize_signal,
    quantize_signal_with_intervals,
    discrete_fourier_transform,
    inverse_discrete_fourier_transform,
    get_frequency_bins
)

import importlib.util
from pathlib import Path

from DSP_Task_TEST_functions import (
    ReadSignalFile
)
import signalcompare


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


def read_amplitude_phase_file(file_path):
    indices = []
    amplitudes = []
    phases = []
    with open(file_path, "r") as file:
        for _ in range(3):
            if not file.readline():
                raise ValueError(f"Missing signal header in {file_path}.")
        for line_number, line in enumerate(file, start=4):
            values = line.split()
            if not values:
                continue
            if len(values) != 3:
                raise ValueError(
                    f"Expected index, amplitude, and phase at "
                    f"{file_path}:{line_number}."
                )
            indices.append(int(values[0]))
            amplitudes.append(float(values[1]))
            phases.append(float(values[2]))

    if not indices:
        raise ValueError(f"No amplitude/phase values found in {file_path}.")
    return indices, amplitudes, phases


def values_match(actual, expected, tolerance=0.001):
    return (
        len(actual) == len(expected)
        and all(
            abs(actual_value - expected_value) < tolerance
            for actual_value, expected_value in zip(actual, expected)
        )
    )


def compare_amplitudes(expected, actual):
    if len(actual) != len(expected):
        return False
    return signalcompare.SignalComapreAmplitude(
        [round(value, 3) for value in expected],
        [round(value, 3) for value in actual]
    )


def report_test(test_name, passed):
    print(
        f"{test_name} Test case passed successfully"
        if passed
        else f"{test_name} Test case failed"
    )
    if not passed:
        raise AssertionError(f"{test_name} test case failed.")


def CompareSignals(test_name, expected_path, actual_signal, eps=0.001):
    expected_indices, expected_samples = ReadSignalFile(str(expected_path))
    actual_indices, actual_samples = actual_signal

    passed = (
        actual_indices == expected_indices
        and len(actual_samples) == len(expected_samples)
        and all(
            abs(actual - expected) < eps
            for actual, expected in zip(actual_samples, expected_samples)
        )
    )
    if passed:
        print(f"{test_name} Test case passed successfully")
    else:
        print(f"{test_name} Test case failed")
    return passed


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

CompareSignals(
    "Addition",
    Path(__file__).parent / "add.txt",
    result
)


# ============================================================
# TEST SUBTRACTION
# ============================================================

result = subtract_signals(
    signal1,
    signal2
)

CompareSignals(
    "Subtraction",
    Path(__file__).parent / "subtract.txt",
    result
)


# ============================================================
# TEST MULTIPLICATION
# ============================================================

result = multiply_signal_by_const(
    signal1,
    5
)

CompareSignals(
    "Multiply by 5",
    Path(__file__).parent / "mul5.txt",
    result
)


# ============================================================
# TEST ADVANCE
# ============================================================

result = shift_signal(
    signal1,
    3
)

CompareSignals(
    "Shift by 3",
    Path(__file__).parent / "advance3.txt",
    result
)


# ============================================================
# TEST DELAY
# ============================================================

result = shift_signal(
    signal1,
    -3
)

CompareSignals(
    "Shift by -3",
    Path(__file__).parent / "delay3.txt",
    result
)


# ============================================================
# TEST FOLDING
# ============================================================

result = reverse_signal(
    signal1
)

CompareSignals(
    "Folding",
    Path(__file__).parent / "folding.txt",
    result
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


# ============================================================
# TASK 5 TESTCASES
# ============================================================

task5_root = Path(__file__).parent

moving_average_root = task5_root / "Moving Average testcases"
moving_average_input = ReadSignalFile(
    str(moving_average_root / "MovingAvg_input.txt")
)
CompareSignals(
    "Moving average (window size 3)",
    moving_average_root / "MovingAvg_out1.txt",
    moving_average(moving_average_input, 3)
)
CompareSignals(
    "Moving average (window size 5)",
    moving_average_root / "MovingAvg_out2.txt",
    moving_average(moving_average_input, 5)
)

derivative_root = task5_root / "Derivative testcases"
derivative_input = ReadSignalFile(
    str(derivative_root / "Derivative_input.txt")
)
CompareSignals(
    "First derivative",
    derivative_root / "1st_derivative_out.txt",
    first_derivative(derivative_input)
)
CompareSignals(
    "Second derivative",
    derivative_root / "2nd_derivative_out.txt",
    second_derivative(derivative_input)
)

convolution_root = task5_root / "Convolution testcases"
convolution_signal1 = ReadSignalFile(
    str(convolution_root / "Signal 1.txt")
)
convolution_signal2 = ReadSignalFile(
    str(convolution_root / "Signal 2.txt")
)
CompareSignals(
    "Convolution",
    convolution_root / "Conv_output.txt",
    convolute(convolution_signal1, convolution_signal2)
)


# ============================================================
# TASK 6 TESTCASES
# ============================================================

fourier_test_cases = Path(__file__).parent / "Fourier testcases"
dft_input = ReadSignalFile(
    str(fourier_test_cases / "DFT_input.txt")
)
(
    expected_dft_indices,
    expected_dft_amplitudes,
    expected_dft_phases
) = read_amplitude_phase_file(
    fourier_test_cases / "DFT_output.txt"
)
dft_amplitudes, dft_phases = discrete_fourier_transform(dft_input)
report_test(
    "DFT amplitude",
    expected_dft_indices == dft_input[0]
    and compare_amplitudes(expected_dft_amplitudes, dft_amplitudes)
)
report_test(
    "DFT phase",
    expected_dft_indices == dft_input[0]
    and signalcompare.SignalComaprePhaseShift(
        expected_dft_phases,
        dft_phases
    )
)

(
    idft_input_indices,
    idft_amplitudes,
    idft_phases
) = read_amplitude_phase_file(
    fourier_test_cases / "IDFT_input.txt"
)
reconstructed = inverse_discrete_fourier_transform(
    idft_amplitudes,
    idft_phases
)
idft_expected = ReadSignalFile(
    str(fourier_test_cases / "IDFT_output.txt")
)
report_test(
    "IDFT amplitude",
    idft_input_indices == expected_dft_indices
    and compare_amplitudes(idft_expected[1], reconstructed)
)

sampling_frequency = 1000.0
frequency_bins = get_frequency_bins(
    len(dft_input[1]),
    sampling_frequency
)
expected_frequency_bins = [
    sampling_frequency * index / len(dft_input[1])
    for index in expected_dft_indices
]
report_test(
    "Frequency bins",
    values_match(frequency_bins, expected_frequency_bins, 1e-12)
)
