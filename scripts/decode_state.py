"""Decode the registers of a large uniqCombined state (RowBinary from clickhouse, first byte = container type)."""
import numpy as np
def decode(path, K=17, width=5):
    b = np.frombuffer(open(path, 'rb').read(), dtype=np.uint8)[1:]
    m = 1 << K; bits = np.unpackbits(b, bitorder='little')[:m * width].reshape(m, width)
    return (bits * (1 << np.arange(width))).sum(1)
