"""Exercise 02: the same Bell state, on a real machine.

The circuit is the one of exercise 01, gate for gate. The simulator
returns only 00 and 11. A real processor also returns 01 and 10, a few
percent of the time, and the split between 00 and 11 is never even.

Nothing is wrong with the circuit. Real qubits decohere while the
circuit runs, each gate applies slightly off, the two-qubit gate is
the worst of them, and the readout itself misreads a qubit now and
then. Those errors are what the word noise covers, and the stray
counts measure them.

The circuit also has to be transpiled for the chosen machine first: a
processor only knows its own small set of gates, and its qubits are
not all connected, so a CX between two qubits that do not touch is
rewritten as several gates, each adding its own error.

Credentials never belong in the repository. The token is read from the
environment:

    export QISKIT_IBM_TOKEN=...           # from quantum.cloud.ibm.com
    uv run python ex02/quantum_noise.py
"""

import os
import sys

import matplotlib.pyplot as plt
from qiskit import QuantumCircuit
from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager
from qiskit.visualization import plot_histogram

SHOTS = 500
IDEAL = {"00", "11"}


def build() -> QuantumCircuit:
    """Return the Bell state circuit of exercise 01, unchanged."""
    circuit = QuantumCircuit(2, 2)
    circuit.h(0)
    circuit.cx(0, 1)
    circuit.measure([0, 1], [0, 1])
    return circuit


def service():
    """Return a connection to the quantum platform, read from the env."""
    token = os.environ.get("QISKIT_IBM_TOKEN")
    if not token:
        raise RuntimeError(
            "set QISKIT_IBM_TOKEN to your IBM Quantum API token"
        )
    from qiskit_ibm_runtime import QiskitRuntimeService

    channel = os.environ.get("QISKIT_IBM_CHANNEL", "ibm_quantum_platform")
    instance = os.environ.get("QISKIT_IBM_INSTANCE")
    return QiskitRuntimeService(channel=channel, token=token,
                                instance=instance)


def run_on_hardware(circuit: QuantumCircuit) -> tuple[dict, str]:
    """Send the circuit to the least busy real machine and wait."""
    from qiskit_ibm_runtime import SamplerV2

    connection = service()
    backend = connection.least_busy(operational=True, simulator=False,
                                    min_num_qubits=circuit.num_qubits)
    print(f"running on {backend.name}, {backend.num_qubits} qubits")
    passes = generate_preset_pass_manager(optimization_level=1,
                                          backend=backend)
    native = passes.run(circuit)
    print(f"transpiled depth {native.depth()}, "
          f"gates {dict(native.count_ops())}")
    job = SamplerV2(mode=backend).run([native], shots=SHOTS)
    print(f"job {job.job_id()} queued, this can take a while")
    result = job.result()[0]
    return result.data.c.get_counts(), backend.name


def main() -> None:
    """Run the Bell circuit on real hardware and show the noise."""
    circuit = build()
    print(circuit.draw(output="text"))
    try:
        counts, machine = run_on_hardware(circuit)
    except Exception as error:          # network, auth and qiskit errors
        print(f"error: {error}", file=sys.stderr)
        print("no run happened, so nothing is plotted", file=sys.stderr)
        return

    total = sum(counts.values())
    noise = sum(count for outcome, count in counts.items()
                if outcome not in IDEAL)
    for outcome in sorted(counts):
        share = 100 * counts[outcome] / total
        mark = "" if outcome in IDEAL else "   <- noise"
        print(f"|{outcome}> : {counts[outcome]:>4}  ({share:.1f}%){mark}")
    print(f"\n{100 * noise / total:.1f}% of the shots landed on a state "
          f"the circuit cannot produce")

    plot_histogram(counts, title=f"Bell state on {machine}, {SHOTS} shots")
    plt.show()


if __name__ == "__main__":
    main()
