"""Exercise 03: the Deutsch-Jozsa algorithm.

A hidden function f takes three bits and returns one. It is promised
to be either constant, the same answer for all eight inputs, or
balanced, 0 for exactly four of them and 1 for the other four.

A classical computer has to ask f up to five times: four matching
answers still leave both cases open. This algorithm asks once.

How. The fourth qubit, the ancilla, is prepared in (|0> - |1>)/sqrt(2).
Against that state the oracle does not write its answer anywhere: it
multiplies the branch by -1 whenever f is 1. That is phase kickback,
and after it the three input qubits carry

    sum over x of (-1)^f(x) |x> / sqrt(8)

A constant f puts the same sign everywhere, so the state is still the
even superposition, and a second layer of Hadamards folds it exactly
back to |000>. A balanced f flips half the signs, which is orthogonal
to the even superposition, so |000> has amplitude zero and the
measurement can never return it.

Read it as the subject asks: all qubits 0 means constant, anything
else means balanced.

    uv run python ex03/deutsch-jozsa.py [oracle]
    uv run python ex03/deutsch-jozsa.py --list
"""

import sys

import matplotlib.pyplot as plt
from qiskit import QuantumCircuit, transpile
from qiskit.visualization import plot_histogram
from qiskit_aer import AerSimulator

INPUTS = 3
SHOTS = 500


def constant_zero(circuit: QuantumCircuit) -> None:
    """f(x) = 0 for every x: the oracle does nothing at all."""


def constant_one(circuit: QuantumCircuit) -> None:
    """f(x) = 1 for every x: flip the ancilla whatever the input."""
    circuit.x(INPUTS)


def balanced_parity(circuit: QuantumCircuit) -> None:
    """f(x) = the parity of x: flip the ancilla once per input bit."""
    for qubit in range(INPUTS):
        circuit.cx(qubit, INPUTS)


def balanced_first_bit(circuit: QuantumCircuit) -> None:
    """f(x) = the first bit of x."""
    circuit.cx(0, INPUTS)


def balanced_masked(circuit: QuantumCircuit) -> None:
    """f(x) = the parity of x, then inverted on half the inputs."""
    circuit.x(0)
    for qubit in range(INPUTS):
        circuit.cx(qubit, INPUTS)
    circuit.x(0)
    circuit.x(INPUTS)


ORACLES = {
    "constant-zero": constant_zero,
    "constant-one": constant_one,
    "balanced-parity": balanced_parity,
    "balanced-first-bit": balanced_first_bit,
    "balanced-masked": balanced_masked,
}


def build(oracle) -> QuantumCircuit:
    """Return the full circuit around the given oracle."""
    circuit = QuantumCircuit(INPUTS + 1, INPUTS)
    # The ancilla has to sit in |-> for the phase kickback to work.
    circuit.x(INPUTS)
    circuit.h(range(INPUTS + 1))
    circuit.barrier()
    oracle(circuit)
    circuit.barrier()
    circuit.h(range(INPUTS))
    circuit.measure(range(INPUTS), range(INPUTS))
    return circuit


def verdict(counts: dict) -> str:
    """Return constant when every shot read all zeros, else balanced."""
    zeros = "0" * INPUTS
    return "Constant" if set(counts) == {zeros} else "Balanced"


def main() -> None:
    """Run the algorithm on the chosen oracle and report the verdict."""
    name = sys.argv[1] if len(sys.argv) > 1 else "balanced-parity"
    if name in ("--list", "-l"):
        for key, function in ORACLES.items():
            print(f"{key:<20}{function.__doc__.splitlines()[0]}")
        return
    if name not in ORACLES:
        print(f"error: no oracle named {name}, try --list", file=sys.stderr)
        return

    try:
        circuit = build(ORACLES[name])
        print(circuit.draw(output="text"))
        simulator = AerSimulator()
        job = simulator.run(transpile(circuit, simulator), shots=SHOTS)
        counts = job.result().get_counts()
    except Exception as error:          # qiskit raises many kinds
        print(f"error: {error}", file=sys.stderr)
        return

    for outcome in sorted(counts):
        print(f"|{outcome}> : {counts[outcome]:>4}")
    print(f"\noracle {name} is {verdict(counts)}")

    circuit.draw(output="mpl")
    plot_histogram(counts, title=f"Deutsch-Jozsa, oracle {name}")
    plt.show()


if __name__ == "__main__":
    main()
