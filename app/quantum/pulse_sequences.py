"""Build QAA and QAOA pulse sequences for the Pulser simulator.

QAA (Quantum Adiabatic Algorithm):
    Adiabatic sweep from ground state to MIS solution.
    Simpler, fewer parameters, good baseline.

QAOA (Quantum Approximate Optimization Algorithm):
    Alternating cost/mixer layers. More tunable.
"""

from __future__ import annotations

import numpy as np

from pulser import Pulse, Register, Sequence
from pulser.waveforms import InterpolatedWaveform, ConstantWaveform

from app.quantum.device import DEVICE


def build_qaa_sequence(
    register: Register,
    duration_ns: int = 4000,
) -> Sequence:
    """Build a Quantum Adiabatic Algorithm pulse sequence.

    The adiabatic sweep:
    - Detuning (delta): ramps from negative to positive
    - Rabi frequency (Omega): ramps up, holds, ramps down (smooth envelope)

    This causes the system to evolve from the ground state (all |0>)
    to the MIS solution, where the Rydberg blockade prevents conflicting
    atoms from both being in |1>.
    """
    seq = Sequence(register, DEVICE)
    seq.declare_channel("global", "rydberg_global")

    # Maximum amplitude (Rabi frequency) in rad/us
    max_omega = DEVICE.channels["rydberg_global"].max_amp or 10.0
    omega_max = min(max_omega * 0.8, 10.0)

    # Detuning range in rad/us
    delta_start = -5.0
    delta_end = 5.0

    # Build smooth adiabatic waveforms
    omega_wf = InterpolatedWaveform(
        duration_ns,
        [0.0, omega_max, omega_max, 0.0],
    )

    # delta(t): smooth ramp from negative to positive
    delta_wf = InterpolatedWaveform(
        duration_ns,
        [delta_start, delta_start * 0.3, delta_end * 0.3, delta_end],
    )

    pulse = Pulse(omega_wf, delta_wf, 0.0)
    seq.add(pulse, "global")

    return seq


def build_qaoa_sequence(
    register: Register,
    params: list[tuple[float, float]] | None = None,
    n_layers: int = 2,
) -> Sequence:
    """Build an analog QAOA pulse sequence.

    Each layer alternates:
    - Cost phase: apply detuning only (atoms evolve under Ising Hamiltonian)
    - Mixer phase: apply Rabi drive only (rotate between |0> and |1>)
    """
    if params is None:
        params = [(500, 300)] * n_layers

    seq = Sequence(register, DEVICE)
    seq.declare_channel("global", "rydberg_global")

    max_omega = DEVICE.channels["rydberg_global"].max_amp or 10.0
    omega = min(max_omega * 0.8, 10.0)
    delta = 5.0

    min_duration = 16

    for cost_dur, mixer_dur in params:
        cost_dur_int = max(int(cost_dur), min_duration)
        mixer_dur_int = max(int(mixer_dur), min_duration)

        # Ensure durations are multiples of 4 (Pulser requirement)
        cost_dur_int = max((cost_dur_int // 4) * 4, min_duration)
        mixer_dur_int = max((mixer_dur_int // 4) * 4, min_duration)

        # Cost layer: detuning only
        cost_pulse = Pulse.ConstantDetuning(
            ConstantWaveform(cost_dur_int, 0.01),
            delta,
            0.0,
        )
        seq.add(cost_pulse, "global")

        # Mixer layer: Rabi drive
        mixer_pulse = Pulse.ConstantAmplitude(
            omega,
            ConstantWaveform(mixer_dur_int, 0.0),
            0.0,
        )
        seq.add(mixer_pulse, "global")

    return seq
