"""Bridge to the existing C++ exchange over its line-oriented order protocol."""
from decimal import Decimal
from pathlib import Path
import os
import subprocess


BINARY = Path(__file__).resolve().parents[1] / ('exchange.exe' if os.name == 'nt' else 'exchange')
MAX_INT = 2**63 - 1


class NativeBook:
    """One exchange per simulation. Each synthetic quote lasts for one order."""

    def __init__(self, depth=None, binary=BINARY):
        if depth is not None and (type(depth) is not int or not 0 < depth <= MAX_INT):
            raise ValueError('Depth must be a positive integer within int64 range')
        self.depth = depth
        self.binary = binary

    def __enter__(self):
        if not self.binary.is_file():
            raise FileNotFoundError('Missing native exchange. Run build.ps1 or compile exchange.cpp first.')
        self.proc = subprocess.Popen([str(self.binary)], stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, text=True, encoding='ascii')
        self.sequence = 0
        return self

    def __exit__(self, kind, value, traceback):
        if kind is not None:
            self.proc.kill()
        self.proc.communicate()
        if kind is None and self.proc.returncode:
            raise RuntimeError(f'Exchange exited with code {self.proc.returncode}')

    def read(self, event):
        line = self.proc.stdout.readline().split()
        if not line or line[0] != event:
            raise RuntimeError(f'Expected {event} from exchange, received {line}')
        return tuple(map(int, line[1:]))

    def execute(self, buy, requested, price):
        # The exchange treats prices as integer ticks. Choose an exact scale
        # per order because no resting orders survive between daily auctions.
        scale = 10 ** max(0, -price.as_tuple().exponent)
        ticks = int(price * scale)
        if not (0 < ticks <= MAX_INT and 0 < requested <= MAX_INT):
            raise ValueError('Order outside native int64 range')
        available = min(self.depth or requested, requested)
        maker, taker = ('S','B') if buy else ('B','S')
        self.proc.stdin.write(f'{maker} {available} {ticks}\n{taker} {requested} 0\n')
        self.proc.stdin.flush()
        mid, tid = self.sequence + 1, self.sequence + 2
        self.sequence = tid
        if self.read('A') != (mid, available, 0):
            raise RuntimeError('Exchange rejected synthetic quote')
        order, counterparty, filled, execution = self.read('F')
        ack = self.read('A')
        if ((order, counterparty) != (tid, mid) or filled != available or
                execution != ticks or ack != (tid, 0, requested-filled)):
            raise RuntimeError('Unexpected exchange fill or expiration')
        return filled, Decimal(execution) / scale
