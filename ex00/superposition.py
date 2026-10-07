"""Exercise 00: one qubit in superposition.

A qubit starts in |0>. The Hadamard gate turns it into

    (|0> + |1>) / sqrt(2)

which is not "0 or 1, we do not know yet". The qubit really holds
both, with an amplitude of 1/sqrt(2) each. A measurement squares those
amplitudes, so each outcome has a probability of 1/2, and the qubit
stops being in superposition the moment it is read.

Over 500 shots the counts land near 250 and 250, never exactly, in the
same way 500 coin flips rarely split 250/250.

    uv run python ex00/superposition.py
"""

import sys

import matplotlib.pyplot as plt
from qiskit import QuantumCircuit, transpile
from qiskit.visualization import plot_histogram
from qiskit_aer import AerSimulator

SHOTS = 500


def build() -> QuantumCircuit:
    """Return a one qubit circuit put into an even superposition."""
    circuit = QuantumCircuit(1, 1)
    circuit.h(0)
    circuit.measure(0, 0)
    return circuit


def main() -> None:
    """Build the circuit, run it on the simulator, show the results."""
    try:
        circuit = build()
        print(circuit.draw(output="text"))
        simulator = AerSimulator()
        job = simulator.run(transpile(circuit, simulator), shots=SHOTS)
        counts = job.result().get_counts()
    except Exception as error:          # qiskit raises many kinds
        print(f"error: {error}", file=sys.stderr)
        return

    for outcome in sorted(counts):
        share = 100 * counts[outcome] / SHOTS
        print(f"|{outcome}> : {counts[outcome]:>4}  ({share:.1f}%)")

    circuit.draw(output="mpl")
    plot_histogram(counts, title=f"One qubit in superposition, "
                                 f"{SHOTS} shots")
    plt.show()


if __name__ == "__main__":
    main()
