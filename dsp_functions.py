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


def direct_correlation(
    signal1: Signal,
    signal2: Signal,
    periodic: bool = True
) -> tuple[list[int], list[float]]:
    """Compute normalized cross-correlation for lags 0 through N - 1."""
    indices1, samples1 = signal1
    indices2, samples2 = signal2
    if len(samples1) != len(samples2):
        raise ValueError("Correlation requires two signals with the same length.")
    if not samples1:
        return [], []

    count = len(samples1)
    output_lags = list(range(count))
    output_samples = []

    for lag in output_lags:
        correlation = 0.0
        overlap_count = 0
        for index in range(count):
            if periodic:
                second_index = (index + lag) % count
                correlation += samples1[index] * samples2[second_index]
                overlap_count += 1
            else:
                second_index = index + lag
                if 0 <= second_index < count:
                    correlation += samples1[index] * samples2[second_index]
                    overlap_count += 1

        if overlap_count == 0:
            output_samples.append(0.0)
            continue

        if periodic:
            denominator = math.sqrt(
                sum(sample * sample for sample in samples1)
                * sum(sample * sample for sample in samples2)
            )
        else:
            shifted_samples = []
            shifted_index = 0
            for index in range(count):
                second_index = index + lag
                if 0 <= second_index < count:
                    shifted_samples.append(samples2[second_index])
                    shifted_index += 1
            first_overlap = [
                samples1[index]
                for index in range(count)
                if 0 <= index + lag < count
            ]
            denominator = math.sqrt(
                sum(sample * sample for sample in first_overlap)
                * sum(sample * sample for sample in shifted_samples)
            )

        output_samples.append(
            correlation / denominator if denominator != 0 else 0.0
        )

    return output_lags, output_samples


def calculate_time_delay(correlation, sampling_frequency):
    if sampling_frequency <= 0:
        raise ValueError("The sampling frequency must be greater than zero.")

    lags, correlation_samples = correlation
    if not correlation_samples:
        raise ValueError("The correlation result is empty.")

    maximum_index = 0
    maximum_value = abs(correlation_samples[0])
    for index in range(1, len(correlation_samples)):
        current_value = abs(correlation_samples[index])
        if current_value > maximum_value:
            maximum_value = current_value
            maximum_index = index

    lag = lags[maximum_index]
    time_delay = lag * (1.0 / sampling_frequency)
    return time_delay


def classify_by_correlation(
    test_signal: Signal,
    class_a_templates: list[Signal],
    class_b_templates: list[Signal],
    periodic: bool = True
) -> tuple[str, float, float]:
    """Classify a signal using average maximum correlation per category."""
    class_a_scores = []
    for template in class_a_templates:
        _, correlation_samples = direct_correlation(
            test_signal,
            template,
            periodic
        )
        class_a_scores.append(
            max(abs(sample) for sample in correlation_samples)
        )

    class_b_scores = []
    for template in class_b_templates:
        _, correlation_samples = direct_correlation(
            test_signal,
            template,
            periodic
        )
        class_b_scores.append(
            max(abs(sample) for sample in correlation_samples)
        )

    if not class_a_scores or not class_b_scores:
        raise ValueError("Both categories must contain at least one template.")

    class_a_average = sum(class_a_scores) / len(class_a_scores)
    class_b_average = sum(class_b_scores) / len(class_b_scores)
    classification = "Class A" if class_a_average >= class_b_average else "Class B"
    return classification, class_a_average, class_b_average


def select_fir_window(stop_band_attenuation: float) -> tuple[str, float]:
    """Select a window and its filter-order constant from attenuation."""
    if stop_band_attenuation < 21:
        return "Rectangular", 0.9
    if stop_band_attenuation <= 44:
        return "Hanning", 3.1
    if stop_band_attenuation <= 53:
        return "Hamming", 3.3
    return "Blackman", 5.5


def calculate_fir_length(
    sampling_frequency: float,
    transition_width: float,
    stop_band_attenuation: float
) -> tuple[int, str]:
    """Calculate odd coefficient count N and the selected window name."""
    if sampling_frequency <= 0:
        raise ValueError("The sampling frequency must be greater than zero.")
    if transition_width <= 0:
        raise ValueError("The transition width must be greater than zero.")

    window_name, window_constant = select_fir_window(
        stop_band_attenuation
    )
    normalized_transition_width = transition_width / sampling_frequency
    N = math.ceil(window_constant / normalized_transition_width)
    if N % 2 == 0:
        N += 1
    return N, window_name


def window_value(
    window_name: str,
    n: int,
    N: int
) -> float:
    """Return a window sample for indices from -M to M."""
    if N < 1:
        raise ValueError("The coefficient count N must be greater than zero.")

    angle = 2 * math.pi * n / N

    if window_name == "Rectangular":
        return 1.0
    if window_name == "Hanning":
        return 0.5 + 0.5 * math.cos(angle)
    if window_name == "Hamming":
        return 0.54 + 0.46 * math.cos(angle)
    if window_name == "Blackman":
        return (
            0.42
            + 0.5 * math.cos(
                2 * math.pi * n / (N - 1)
            )
            + 0.08 * math.cos(
                4 * math.pi * n / (N - 1)
            )
        )
    raise ValueError("Unknown window name.")


def sinc(value: float) -> float:
    if abs(value) < 1e-12:
        return 1.0
    return math.sin(math.pi * value) / (math.pi * value)


def design_fir_filter(
    filter_type: str,
    sampling_frequency: float,
    stop_band_attenuation: float,
    transition_width: float,
    cutoff1: float,
    cutoff2: float | None = None
) -> tuple[Signal, int, str]:
    """Design symmetric FIR coefficients using the window method."""
    filter_type = filter_type.strip().lower()
    N, window_name = calculate_fir_length(
        sampling_frequency,
        transition_width,
        stop_band_attenuation
    )
    midpoint = (N - 1) // 2
    half_transition = transition_width / 2

    normalized_cutoff1 = 0.0
    normalized_cutoff2 = 0.0
    if filter_type == "low":
        normalized_cutoff1 = (
            cutoff1 + half_transition
        ) / sampling_frequency
    elif filter_type == "high":
        normalized_cutoff1 = (
            cutoff1 - half_transition
        ) / sampling_frequency
    elif filter_type in ("band pass", "bandpass", "band"):
        if cutoff2 is None:
            raise ValueError("Band-pass filtering requires two cutoff frequencies.")
        normalized_cutoff1 = (
            cutoff1 - half_transition
        ) / sampling_frequency
        normalized_cutoff2 = (
            cutoff2 + half_transition
        ) / sampling_frequency
    elif filter_type in ("band stop", "bandstop", "band reject"):
        if cutoff2 is None:
            raise ValueError("Band-stop filtering requires two cutoff frequencies.")
        normalized_cutoff1 = (
            cutoff1 + half_transition
        ) / sampling_frequency
        normalized_cutoff2 = (
            cutoff2 - half_transition
        ) / sampling_frequency
    else:
        raise ValueError(
            "Filter type must be low, high, band pass, or band stop."
        )

    coefficients = []
    for index in range(-midpoint, midpoint + 1):
        if filter_type == "low":
            ideal = (
                2 * normalized_cutoff1
                * sinc(2 * normalized_cutoff1 * index)
            )
        elif filter_type == "high":
            low_pass = (
                2 * normalized_cutoff1
                * sinc(2 * normalized_cutoff1 * index)
            )
            ideal = (1.0 if index == 0 else 0.0) - low_pass
        elif filter_type in ("band pass", "bandpass", "band"):
            low_pass1 = (
                2 * normalized_cutoff1
                * sinc(2 * normalized_cutoff1 * index)
            )
            low_pass2 = (
                2 * normalized_cutoff2
                * sinc(2 * normalized_cutoff2 * index)
            )
            ideal = low_pass2 - low_pass1
        else:
            low_pass1 = (
                2 * normalized_cutoff1
                * sinc(2 * normalized_cutoff1 * index)
            )
            low_pass2 = (
                2 * normalized_cutoff2
                * sinc(2 * normalized_cutoff2 * index)
            )
            ideal = (
                (1.0 if index == 0 else 0.0)
                - low_pass2
                + low_pass1
            )

        coefficients.append(
            ideal * window_value(window_name, index, N)
        )

    indices = list(range(-midpoint, midpoint + 1))
    return (indices, coefficients), N, window_name


def fast_convolute(signal1: Signal, signal2: Signal) -> Signal:
    """Fast convolution using the project's DFT and inverse DFT functions."""
    indices1, samples1 = signal1
    indices2, samples2 = signal2
    if not samples1 or not samples2:
        return [], []

    output_length = len(samples1) + len(samples2) - 1

    padded1 = samples1 + [0.0] * (output_length - len(samples1))
    padded2 = samples2 + [0.0] * (output_length - len(samples2))
    amplitudes1, phases1 = discrete_fourier_transform(padded1)
    amplitudes2, phases2 = discrete_fourier_transform(padded2)

    result_amplitudes = [
        amplitude1 * amplitude2
        for amplitude1, amplitude2 in zip(amplitudes1, amplitudes2)
    ]
    result_phases = [
        phase1 + phase2
        for phase1, phase2 in zip(phases1, phases2)
    ]
    result = inverse_discrete_fourier_transform(
        result_amplitudes,
        result_phases
    )
    output_start = indices1[0] + indices2[0]
    output_indices = [
        output_start + offset
        for offset in range(output_length)
    ]
    return output_indices, result
