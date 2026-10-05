from typing import TypeAlias

Signal: TypeAlias = tuple[list[int], list[float]]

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