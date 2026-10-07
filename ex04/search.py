"""Exercise 04: Grover's search.

The problem: among N = 2^n unsorted items, find the ones an oracle
recognises. A classical computer has to try them, N/2 on average and N
in the worst case, so the cost is O(N). Grover finds them in about
sqrt(N) steps, so the cost is O(sqrt(N)).

Why it works, geometrically. Start with the even superposition of all
N items. It sits almost perpendicular to the marked items, leaning
towards them by a tiny angle: the chance of reading a marked item by
luck is M/N. One Grover step is two reflections:

* the oracle flips the sign of the marked items, which is a reflection
  about the unmarked subspace;
* the diffuser reflects about the starting superposition.

Two reflections make a rotation, always by the same small angle, and
always towards the marked items. Each step adds that angle, so the
amplitude of the marked items grows steadily rather than by chance,
and after about pi/4 * sqrt(N/M) steps the state has rotated almost
onto them.

Stopping matters. The rotation does not halt on its own: keep going
past the best point and the state turns away again and the answer
degrades.

Nothing here comes from a library search routine. The oracle, the
diffuser and the number of steps are all built below from plain gates.
The code takes the number of qubits and the marked items as arguments,
works for any n of 2 or more, and needs no edit to do it.

    uv run python ex04/search.py                 # 3 qubits, item 101
    uv run python ex04/search.py 4 1011
    uv run python ex04/search.py 4 1011 0110
"""

import math
import sys

import matplotlib.pyplot as plt
from qiskit import QuantumCircuit, transpile
from qiskit.visualization import plot_histogram
from qiskit_aer import AerSimulator

SHOTS = 500
MIN_QUBITS = 2


def phase_flip(circuit: QuantumCircuit, qubits: list[int]) -> None:
    """Flip the sign of the all-ones state, and of nothing else.

    A controlled-Z on every qubit at once. Qiskit has no gate for that
    at any width, so it is written as H, a multi-controlled NOT, H on
    the last qubit, which is the same operation.
    """
    last = qubits[-1]
    if len(qubits) == 1:
        circuit.z(last)
        return
    circuit.h(last)
    circuit.mcx(qubits[:-1], last)
    circuit.h(last)


def oracle(circuit: QuantumCircuit, qubits: list[int],
           targets: list[str]) -> None:
    """Flip the sign of every marked item, leaving the others alone.

    Each target is turned into the all-ones state by flipping the
    qubits that should read 0, the sign flip is applied, and the
    flips are undone so the next target starts clean.
    """
    for target in targets:
        zeros = [qubits[position] for position, bit
                 in enumerate(reversed(target)) if bit == "0"]
        if zeros:
            circuit.x(zeros)
        phase_flip(circuit, qubits)
        if zeros:
            circuit.x(zeros)


def diffuser(circuit: QuantumCircuit, qubits: list[int]) -> None:
    """Reflect the state about the even superposition.

    H and X map the even superposition onto the all-ones state, the
    sign flip reflects about it, and the same gates map everything
    back.
    """
    circuit.h(qubits)
    circuit.x(qubits)
    phase_flip(circuit, qubits)
    circuit.x(qubits)
    circuit.h(qubits)


def rounds(qubits: int, marked: int) -> int:
    """Return how many Grover steps bring the marked items up best."""
    if marked <= 0:
        return 0
    total = 2 ** qubits
    if marked >= total:
        return 0
    return max(1, math.floor(math.pi / 4 * math.sqrt(total / marked)))


def build(qubits: int, targets: list[str]) -> tuple[QuantumCircuit, int]:
    """Return the search circuit and the number of steps it runs."""
    register = list(range(qubits))
    circuit = QuantumCircuit(qubits, qubits)
    # Start from the even superposition: every item equally likely.
    circuit.h(register)
    steps = rounds(qubits, len(targets))
    for _ in range(steps):
        circuit.barrier()
        oracle(circuit, register, targets)
        diffuser(circuit, register)
    circuit.measure(register, register)
    return circuit, steps


def read_arguments(argv: list[str]) -> tuple[int, list[str]]:
    """Return the number of qubits and the marked items, checked."""
    qubits = int(argv[0]) if argv else 3
    targets = list(argv[1:]) or ["1" * qubits if qubits < 3 else "101"]
    if qubits < MIN_QUBITS:
        raise ValueError(f"the search needs at least {MIN_QUBITS} qubits")
    for target in targets:
        if len(target) != qubits or set(target) - {"0", "1"}:
            raise ValueError(
                f"'{target}' is not {qubits} bits of 0 and 1"
            )
    if len(set(targets)) != len(targets):
        raise ValueError("the same item is marked twice")
    return qubits, sorted(set(targets))


def main() -> None:
    """Search for the marked items and report what came out."""
    try:
        qubits, targets = read_arguments(sys.argv[1:])
        circuit, steps = build(qubits, targets)
        simulator = AerSimulator()
        job = simulator.run(transpile(circuit, simulator), shots=SHOTS)
        counts = job.result().get_counts()
    except (ValueError, IndexError) as error:
        print(f"error: {error}", file=sys.stderr)
        return
    except Exception as error:          # qiskit raises many kinds
        print(f"error: {error}", file=sys.stderr)
        return

    total = 2 ** qubits
    print(circuit.draw(output="text", fold=120))
    print(f"\n{qubits} qubits, {total} items, marked {targets}")
    print(f"{steps} Grover steps, against {total // 2} guesses on average "
          f"for a classical search")

    found = sum(counts.get(target, 0) for target in targets)
    for outcome, count in sorted(counts.items(), key=lambda item: -item[1]):
        mark = "  <- marked" if outcome in targets else ""
        print(f"|{outcome}> : {count:>4}  "
              f"({100 * count / SHOTS:5.1f}%){mark}")
    print(f"\nthe marked items took {100 * found / SHOTS:.1f}% of the "
          f"shots, against {100 * len(targets) / total:.1f}% by luck")

    plot_histogram(counts, title=f"Grover on {qubits} qubits, "
                                 f"marked {', '.join(targets)}")
    plt.show()


if __name__ == "__main__":
    main()
