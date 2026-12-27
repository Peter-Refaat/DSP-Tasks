# DSP Studio

DSP Studio is a desktop application for exploring and processing discrete-time
signals. The interface is built with Tkinter, and Matplotlib is used to plot
signals.

## Features

- Load signals from text files or generate sine and cosine signals.
- Plot up to two selected signals in discrete or continuous mode.
- Add, subtract, scale, shift, and reverse signals.
- Apply moving averages, derivatives, convolution, quantization, and FIR
  filters.
- Compute DFT and IDFT, frequency bins, cross-correlation, and time delay.
- Classify a signal against two folders of correlation templates.
- View quantization results and save FIR coefficients or filtered signals.

## Requirements

- Python 3.10 or later
- Tkinter
- Matplotlib

Tkinter is included with most standard Windows Python installations. To create
a virtual environment and install Matplotlib from PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install matplotlib
```

## Run

From the project directory:

```powershell
python main.py
```

DSP Studio opens maximized with a navy theme. Load a signal from the Signal
Library or use the **Generate** tab to create a sine or cosine signal. Select
signals in the library, then use the **Process** tab to plot or apply an
operation. Selection order matters for operations that use two signals.

When generating a sinusoid, the sampling frequency must be greater than twice
the analog frequency (`Fs > 2f`).

## Run the tests

From the project directory:

```powershell
python test.py
```

The test runner compares DSP operation results against the included test
fixtures. Test data is organized in folders by task, including basic
operations, convolution, correlation, derivatives, FIR filters, Fourier
transforms, moving averages, and quantization.

## Signal text files

The signal loader supports:

- Files with three header lines followed by whitespace-separated
  `index sample` rows.
- One-column files containing one sample value per line.

The test fixtures also include Fourier amplitude/phase files used by the test
runner.

## Project files

- `main.py` — Tkinter desktop interface.
- `dsp_functions.py` — signal generation and DSP algorithms.
- `DSP_Task_TEST_functions.py` — signal file reader and legacy comparison
  helpers.
- `signalcompare.py` — amplitude and phase comparison helpers.
- `test.py` — regression tests using the included testcase data.
