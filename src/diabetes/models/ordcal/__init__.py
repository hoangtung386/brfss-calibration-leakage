"""ORDCAL: ordinal additive network with a cell-wise calibration penalty.

``encoding`` builds the inputs, ``architecture`` the network, ``penalty`` the
loss term, and ``model`` the estimator used by the registry.
"""

from diabetes.models.ordcal.model import ORDCAL

__all__ = ["ORDCAL"]
