import math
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
