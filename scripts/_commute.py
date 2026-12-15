"""Shared indoor initialization for the Q6/Q7 commute simulations."""
import jos3
import numpy as np

SETTLE_MINUTES = 120

def initial_model():
    """Settle using the same clothing and indoor conditions as the commute."""
    m = jos3.JOS3(height=1.72, weight=68, age=25, sex='male')
    m.Ta, m.Tr, m.RH, m.Va, m.PAR = 26.0, 26.0, 50.0, 0.1, 1.2
    m.Icl = np.r_[0.0, np.full(16, 0.3)]
    m.simulate(SETTLE_MINUTES, 60, output=False)
    return m
