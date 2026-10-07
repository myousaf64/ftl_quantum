"""Exercise 01: two qubits in a Bell state.

The Hadamard gate puts the first qubit in superposition. The
controlled-NOT then flips the second qubit whenever the first one is
1, which gives

    (|00> + |11>) / sqrt(2)

The missing terms are the point. |01> and |10> have an amplitude of
zero, so the two qubits never disagree. Neither one has a value of its
own before it is measured, yet reading one fixes the other at once,
however far apart they are. That is entanglement, and it is why the
state cannot be written as one qubit times another.

Over 500 shots only 00 and 11 come out.

    uv run python ex01/entanglement.py
"""

import sys

import matplotlib.pyplot as plt
from qiskit import QuantumCircuit, transpile
from qiskit.visualization import plot_histogram
from qiskit_aer import AerSimulator

SHOTS = 500


def build() -> QuantumCircuit:
    """Return the two qubit circuit that makes a Bell state."""
    circuit = QuantumCircuit(2, 2)
    circuit.h(0)
    circuit.cx(0, 1)
    circuit.measure([0, 1], [0, 1])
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
    unexpected = sorted(set(counts) - {"00", "11"})
    print(f"states that should never appear: {unexpected or 'none'}")

    circuit.draw(output="mpl")
    plot_histogram(counts, title=f"Bell state, {SHOTS} shots")
    plt.show()


if __name__ == "__main__":
    main()
