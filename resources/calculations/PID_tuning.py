#---------------------------------------------------------------------------------------------------
#   PID_tuning.py calculates PID gains automatically from a recorded open loop step test
#   using the Ziegler-Nichols step response (reaction curve) method
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
#   How to do a step test
#---------------------------------------------------------------------------------------------------
#   1. Turn the PID OFF (open loop), and hold the output (e.g. Throttle duty cycle) at a steady value
#   2. Start a recording in the GUI and wait for the reading (e.g. TPS %) to settle
#   3. Suddenly change the output to a new steady value (the "step") and leave it there
#   4. Wait for the reading to settle at its new value, then stop the recording
#   5. From the GUI Update folder run:
#         python -m resources.calculations.PID_tuning "recordings\recording_<date>.txt"
#
#   The recording rate must be fast compared to how quickly the system responds, otherwise the
#   dead time L cannot be measured properly (aim for at least ~10 samples during the rise)
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
#   Imports
#---------------------------------------------------------------------------------------------------

import numpy as np

import argparse

from typing import Any, Sequence


def ziegler_nichols_step(time : Sequence[float],
                         input_signal : Sequence[float],
                         output_signal : Sequence[float],
                         step_index : int | None = None,
                         smoothing_window : int = 1
                         ) -> dict[str, Any]:
    """
    Calculates the Ziegler-Nichols PID gains from an open loop step test (the reaction curve method)

    The steps are:
    1. Find when the step happened, and how big it was (delta_u)
    2. Find how much the output changed once it settled (delta_y), so the process gain is K = delta_y / delta_u
    3. Find the point of steepest slope on the output curve, and draw a tangent line through it
    4. Where the tangent crosses the starting value gives the dead time L (measured from the step)
    5. Where the tangent crosses the final value gives L + T, so T is the time constant
    6. Kp = 1.2 * T / (K * L),  Ti = 2 * L,  Td = 0.5 * L,  Ki = Kp / Ti,  Kd = Kp * Td

    Parameters
    ----------
    time : Sequence[float]
        The time of each sample [s]
    input_signal : Sequence[float]
        What was being changed during the step test, IE the actuator (e.g. Throttle duty cycle [%])
    output_signal : Sequence[float]
        What was being measured during the step test, IE the sensor (e.g. TPS reading [%])
    step_index : int | None
        The sample index where the step happens, if None it is found automatically as the biggest jump in input_signal
    smoothing_window : int
        Number of samples to average the output over before finding the steepest slope, helps with noisy sensors (1 = no smoothing)

    Returns
    -------
    dict[str, Any]
        K, L, T (process model), kp, ki, kd, Ti, Td (the PID gains), plus extra values used in the calculation
        and a list of warnings if anything looked suspicious
    """

    t = np.asarray(time, dtype=float)
    u = np.asarray(input_signal, dtype=float)
    y = np.asarray(output_signal, dtype=float)

    # Remove any samples that could not be read (nan) so they dont break the math
    valid = ~(np.isnan(t) | np.isnan(u) | np.isnan(y))
    t, u, y = t[valid], u[valid], y[valid]

    if len(t) < 10:
        raise ValueError('Need at least 10 samples to calculate the step response, got ' + str(len(t)))

    warnings : list[str] = []

    # 1. Find the step (the biggest single jump in the input)
    if step_index is None:
        step_index = int(np.argmax(np.abs(np.diff(u)))) + 1

    if step_index < 2 or step_index > len(t) - 5:
        raise ValueError('The step is too close to the start or end of the data, record longer before and after the step')

    t_step = t[step_index]

    u_before = float(np.mean(u[:step_index]))
    u_after = float(np.mean(u[step_index:]))
    delta_u = u_after - u_before

    if delta_u == 0:
        raise ValueError('The input never changed, so there is no step to analyse')

    if np.std(u[step_index:]) > 0.05 * abs(delta_u):
        warnings.append('The input was not held constant after the step, make sure the PID was OFF during the test')

    # 2. Find the starting and final output values
    # Starting value is the average before the step, final value is the average of the last 10% of the data
    n_end = max(3, len(y) // 10)
    y_start = float(np.mean(y[:step_index]))
    y_final = float(np.mean(y[-n_end:]))
    delta_y = y_final - y_start

    if delta_y == 0:
        raise ValueError('The output never changed, so the process gain cannot be found')

    K = delta_y / delta_u # Process gain, how much the output changes per unit of input

    # 3. Find the steepest slope after the step
    y_smooth = y
    if smoothing_window > 1:
        # Moving average to reduce sensor noise, edges are padded so the curve keeps the same length
        padded = np.pad(y, (smoothing_window // 2, smoothing_window - 1 - smoothing_window // 2), mode='edge')
        y_smooth = np.convolve(padded, np.ones(smoothing_window) / smoothing_window, mode='valid')

    t_after = t[step_index - 1:] # Include the sample just before the step so the slope right at the step can be seen
    y_after = y_smooth[step_index - 1:]

    slope = np.gradient(y_after, t_after)

    # The steepest slope in the direction the output moved (works for steps up or down)
    direction = np.sign(delta_y)
    i_max = int(np.argmax(slope * direction))
    max_slope = float(slope[i_max])

    # Check the steepest slope is real and not just sensor noise, by comparing it to the slopes seen before the step
    # (before the step the output should be flat, so any slope there is noise)
    noise_slope = float(np.max(np.abs(np.gradient(y_smooth[:step_index], t[:step_index]))))
    if abs(max_slope) < 3 * noise_slope:
        warnings.append('The sensor noise is almost as steep as the response, so the result is unreliable. '
                        'Increase smoothing_window (--smoothing) or make the step bigger')
    t_inflection = float(t_after[i_max])
    y_inflection = float(y_after[i_max])

    # 4. Tangent line: y = y_inflection + max_slope * (t - t_inflection)
    # Where it crosses y_start gives the end of the dead time
    t_cross_start = t_inflection - (y_inflection - y_start) / max_slope
    L = t_cross_start - t_step

    # 5. Where it crosses y_final gives L + T
    t_cross_final = t_inflection + (y_final - y_inflection) / max_slope
    T = t_cross_final - t_cross_start

    sample_time = float(np.median(np.diff(t)))

    if L < sample_time:
        warnings.append('Dead time L (' + format(L, '.3g') + ' s) is shorter than one sample (' + format(sample_time, '.3g') + ' s), '
                        'so it was set to one sample. Record at a faster rate for a more accurate result')
        L = sample_time

    if T / sample_time < 5:
        warnings.append('The rise only lasted ~' + format(T / sample_time, '.1f') + ' samples, record at a faster rate for a more accurate result')

    # 6. Ziegler-Nichols PID rules
    kp = 1.2 * T / (K * L)
    Ti = 2 * L
    Td = 0.5 * L
    ki = kp / Ti
    kd = kp * Td

    return {
        'K' : K, 'L' : L, 'T' : T,
        'kp' : kp, 'ki' : ki, 'kd' : kd, 'Ti' : Ti, 'Td' : Td,
        't_step' : t_step, 'delta_u' : delta_u, 'delta_y' : delta_y,
        'y_start' : y_start, 'y_final' : y_final,
        'max_slope' : max_slope, 't_inflection' : t_inflection,
        'warnings' : warnings
    }


def load_recording(file_loc : str, columns : Sequence[str]) -> list[np.ndarray]:
    """
    Loads columns from a recording file made by the GUI Recorder (see resources/recording/writer.py)

    Parameters
    ----------
    file_loc : str
        The location of the recording .txt file
    columns : Sequence[str]
        The start of each column name to load, e.g. 'Throttle duty_cycle_PWM' matches 'Throttle duty_cycle_PWM [%]'

    Returns
    -------
    list[np.ndarray]
        One array per requested column, in the same order. Anything that is not a number becomes nan
    """

    # The recordings contain a degree symbol that is not utf-8, so read as latin-1
    with open(file_loc, 'r', encoding='latin-1') as f:
        lines = [line.rstrip('\n').split('\t') for line in f if line.strip()]

    header = lines[0]
    rows = lines[1:]

    def to_float(value : str) -> float:
        try:
            return float(value)
        except ValueError:
            return float('nan')

    data = []
    for column in columns:
        matches = [i for i, name in enumerate(header) if name.startswith(column)]
        if not matches:
            raise KeyError('Column "' + column + '" not found in ' + file_loc)
        i = matches[0]
        data.append(np.array([to_float(row[i]) if i < len(row) else float('nan') for row in rows]))

    return data


def tune_from_recording(file_loc : str,
                        input_column : str = 'Throttle duty_cycle_PWM',
                        output_column : str = 'Throttle AIN_converted_TPS',
                        time_column : str = 'time',
                        **kwargs : Any
                        ) -> dict[str, Any]:
    """
    Loads a step test from a GUI recording and calculates the Ziegler-Nichols PID gains, see ziegler_nichols_step()
    By default it uses the Throttle duty cycle as the input and the TPS reading as the output
    """
    t, u, y = load_recording(file_loc, (time_column, input_column, output_column))
    return ziegler_nichols_step(t, u, y, **kwargs)


def print_results(results : dict[str, Any]) -> None:
    """
    Prints the results of ziegler_nichols_step() in a readable way
    """
    print('Step at t = ' + format(results['t_step'], '.3f') + ' s, input changed by ' + format(results['delta_u'], '.3g')
          + ', output changed by ' + format(results['delta_y'], '.3g'))
    print()
    print('Process model')
    print('  K (process gain)   = ' + format(results['K'], '.4g'))
    print('  L (dead time)      = ' + format(results['L'], '.4g') + ' s')
    print('  T (time constant)  = ' + format(results['T'], '.4g') + ' s')
    print()
    print('Ziegler-Nichols PID gains')
    print('  Kp = 1.2T/(K*L)    = ' + format(results['kp'], '.4g'))
    print('  Ti = 2L            = ' + format(results['Ti'], '.4g') + ' s')
    print('  Td = 0.5L          = ' + format(results['Td'], '.4g') + ' s')
    print('  Ki = Kp/Ti         = ' + format(results['ki'], '.4g'))
    print('  Kd = Kp*Td         = ' + format(results['kd'], '.4g'))

    for warning in results['warnings']:
        print()
        print('WARNING: ' + warning)


#---------------------------------------------------------------------------------------------------
#   Run from the command line, from the GUI Update folder:
#   python -m resources.calculations.PID_tuning "recordings\recording_<date>.txt"
#---------------------------------------------------------------------------------------------------

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Ziegler-Nichols PID tuning from a recorded open loop step test')
    parser.add_argument('file', help='The recording .txt file containing the step test')
    parser.add_argument('--input', default='Throttle duty_cycle_PWM', help='Column name of the input (actuator) that was stepped')
    parser.add_argument('--output', default='Throttle AIN_converted_TPS', help='Column name of the output (sensor) that responded')
    parser.add_argument('--smoothing', type=int, default=1, help="Number of samples to average to reduce noise (1 = off). Increase if the sensor is noisy")
    args = parser.parse_args()

    print_results(tune_from_recording(args.file, args.input, args.output, smoothing_window=args.smoothing))
