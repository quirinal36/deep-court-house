"""Stand-in for the site in tests of the building alone."""
from . import lib as L
def build():
    L.box('test_ground',(-60,-60,-0.5),(80,80,-0.13),'paver','Test',0)
