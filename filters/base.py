"""
The base requirements for a filter. 
"""
from typing import Protocol

# Some kind of thing above that says inputs outputs
class message_filter(Protocol):
    """Base interface for message filters"""
    def registerCallback(self, cb):...
    def signalMessage(self, *msg):...
    
class sync_filter:
    def __init__(self):
        self.bindings = []
        self.buffers = []

    def recv_msg(self, *msg):...
# The idea is we construct the graph with subscription and publishing
# Problem is sync owns a lot of the data when it probably should not
