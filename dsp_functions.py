import math
import cmath
from typing import TypeAlias

Signal: TypeAlias = tuple[list[int], list[float]]
QuantizationResult: TypeAlias = tuple[Signal, Signal, list[str]]
QuantizationDetails: TypeAlias = tuple[list[int], list[str], Signal, Signal]


def generate_sinusoidal_signal(
    amplitude: float,
    phase: float,
    analog_frequency: float,
    sampling_frequency: float,
    sample_count: int,
    use_cosine: bool = False
) -> Signal:
    """Generate x[n] = A sin/cos(2*pi*f*n/Fs + theta)."""
    if sampling_frequency <= 0:
        raise ValueError("The sampling frequency must be greater than zero.")
    if analog_frequency < 0:
        raise ValueError("The analog frequency cannot be negative.")
    if sampling_frequency <= 2 * analog_frequency:
        raise ValueError(
            "The sampling frequency must be greater than twice the "
            "analog frequency (Nyquist sampling theorem)."
        )
    if sample_count <= 0:
        raise ValueError("The number of samples must be greater than zero.")

    indices = list(range(sample_count))
    samples = []
    for index in indices:
        angle = (
            2 * math.pi * analog_frequency * index / sampling_frequency
            + phase
        )
        value = math.cos(angle) if use_cosine else math.sin(angle)
        samples.append(amplitude * value)
    return indices, samples

def add_signals(signals: list[Signal]) -> Signal:
    res: dict[int, float] = {}
    for indices, samples in signals:
        for i in range(len(indices)):
            index = indices[i]
            res[index] = res.get(index, 0) + samples[i]
    res_indices = sorted(res.keys())
    res_samples = [res[i] for i in res_indices]
    return res_indices, res_samples


def multiply_signal_by_const(signal: Signal, const: float) -> Signal:
    indices = signal[0]
    samples = signal[1]
    mult_samples: list[float] = []
    for sample in samples:
        mult_samples.append(sample * const)
    return indices, mult_samples


def subtract_signals(signal1: Signal, signal2: Signal) -> Signal:
    neg_signal2 = multiply_signal_by_const(signal2, -1)
    return add_signals([signal1, neg_signal2])


def shift_signal(signal: Signal, k: int) -> Signal:
    indices = signal[0]
    samples = signal[1]
    res_indices: list[int] = []
    for i in range(len(indices)):
        res_indices.append(indices[i] - k)
    return res_indices, samples


def reverse_signal(signal: Signal) -> Signal:
    indices = signal[0]
    samples = signal[1]
    res_indices = [-index for index in indices]
    res_samples = samples.copy()
    res = sorted(zip(res_indices, res_samples))
    res_indices = [index for index, _ in res]
    res_samples = [sample for _, sample in res]
    return res_indices, res_samples


def moving_average(signal: Signal, window_size: int) -> Signal:
    if not isinstance(window_size, int) or isinstance(window_size, bool):
        raise ValueError("The moving-average window size must be a whole number.")

    indices, samples = signal
    if window_size <= 0:
        raise ValueError("The moving-average window size must be greater than zero.")
    if window_size > len(samples):
        raise ValueError(
            "The moving-average window size cannot exceed the number of samples."
        )

    output_indices = indices[:len(samples) - window_size + 1]
    output_samples = [
        sum(samples[start:start + window_size]) / window_size
        for start in range(len(samples) - window_size + 1)
    ]
    return output_indices, output_samples

# y[n] = x[n] - x[n - 1]
def first_derivative(signal: Signal) -> Signal:
    indices, samples = signal
    return (
        indices[:max(0, len(samples) - 1)],
        [
            samples[index + 1] - samples[index]
            for index in range(len(samples) - 1)
        ]
    )

# y[n] = x[n - 1] + x[n + 1] - 2 * x[n]
def second_derivative(signal: Signal) -> Signal:
    indices, samples = signal
    return (
        indices[:max(0, len(samples) - 2)],
        [
            samples[index + 2]
            - 2 * samples[index + 1]
            + samples[index]
            for index in range(len(samples) - 2)
        ]
    )


def convolute(signal1: Signal, signal2: Signal) -> Signal:
    indices1, samples1 = signal1
    indices2, samples2 = signal2
    if not samples1 or not samples2:
        return [], []

    output_start = indices1[0] + indices2[0]
    output_samples = [0.0] * (len(samples1) + len(samples2) - 1)
    for index1, sample1 in enumerate(samples1):
        for index2, sample2 in enumerate(samples2):
            output_samples[index1 + index2] += sample1 * sample2

    output_indices = [
        output_start + offset
        for offset in range(len(output_samples))
    ]
    return output_indices, output_samples


def quantize_signal(signal: Signal, levels: int) -> QuantizationResult:
    if not isinstance(levels, int) or levels < 2:
        raise ValueError("The number of quantization levels must be at least 2.")

    indices, samples = signal
    minimum = min(samples)
    maximum = max(samples)
    quantized_samples: list[float] = []
    errors: list[float] = []
    encoded_samples: list[str] = []

    if minimum == maximum:
        quantized_samples = samples.copy()
        errors = [0.0 for _ in samples]
        encoded_samples = ["0" * (levels - 1).bit_length() for _ in samples]
    else:
        delta = (maximum - minimum) / levels
        code_width = (levels - 1).bit_length()
        for sample in samples:
            level = min(int((sample - minimum) / delta), levels - 1)
            quantized = minimum + (level + 0.5) * delta
            quantized_samples.append(quantized)
            errors.append(quantized - sample)
            encoded_samples.append(format(level, f"0{code_width}b"))

    return (
        (indices.copy(), quantized_samples),
        (indices.copy(), errors),
        encoded_samples
    )


# 1-based indices to be compatible with the test cases
def quantize_signal_with_intervals(
    signal: Signal,
    levels: int
) -> QuantizationDetails:
    quantized, error, encoded = quantize_signal(signal, levels)
    interval_indices = [
        int(code, 2) + 1
        for code in encoded
    ]
    return interval_indices, encoded, quantized, error


def _discrete_transform(
    coefficients: list[complex],
    inverse: bool = False
) -> list[complex]:
    """Apply the forward or inverse discrete Fourier transform."""
    count = len(coefficients)
    if count == 0:
        return []

    direction = 1 if inverse else -1
    transformed = []
    for output_index in range(count):
        value = sum(
            coefficient * cmath.exp(
                direction * 2j * math.pi * output_index * input_index / count
            )
            for input_index, coefficient in enumerate(coefficients)
        )
        transformed.append(value / count if inverse else value)
    return transformed


def discrete_fourier_transform(
    signal: Signal | list[float],
    sampling_frequency: float | None = None
) -> tuple[list[float], list[float]]:
    """Compute DFT amplitudes and phases for real samples."""
    if sampling_frequency is not None and sampling_frequency <= 0:
        raise ValueError("The sampling frequency must be greater than zero.")

    samples = signal[1] if isinstance(signal, tuple) else signal
    coefficients = _discrete_transform(
        [complex(sample) for sample in samples]
    )
    if not coefficients:
        return [], []

    amplitudes: list[float] = []
    phases: list[float] = []
    for coefficient in coefficients:
        amplitude = abs(coefficient)
        phase = math.atan2(coefficient.imag, coefficient.real)

        if abs(amplitude) < 1e-12:
            amplitude = 0.0
        if abs(phase) < 1e-12:
            phase = 0.0
        amplitudes.append(amplitude)
        phases.append(phase)

    return amplitudes, phases


def inverse_discrete_fourier_transform(
    amplitudes: list[float],
    phases: list[float]
) -> list[float]:
    """Reconstruct real samples from DFT amplitudes and phases."""
    if len(amplitudes) != len(phases):
        raise ValueError("Amplitudes and phases must contain the same length.")

    sample_count = len(amplitudes)
    if sample_count == 0:
        return []

    coefficients = [
        amplitude * cmath.exp(1j * phase)
        for amplitude, phase in zip(amplitudes, phases)
    ]
    return [
        0.0 if abs(sample.real) < 1e-12 else sample.real
        for sample in _discrete_transform(coefficients, inverse=True)
    ]


def get_frequency_bins(
    sample_count: int,
    sampling_frequency: float
) -> list[float]:
    if sampling_frequency <= 0:
        raise ValueError("The sampling frequency must be greater than zero.")
    if sample_count <= 0:
        raise ValueError("The number of samples must be greater than zero.")
    return [
        sampling_frequency * frequency_index / sample_count
        for frequency_index in range(sample_count)
    ]
