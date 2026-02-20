"""Pulser device configuration.

Uses a VirtualDevice for simulation flexibility (no atom count limit),
with the same physics as AnalogDevice (Rydberg channel, blockade radius).
The same register/sequence can run on real Pasqal hardware with minimal changes.
"""

from pulser.devices import AnalogDevice, VirtualDevice

# Get the Rydberg channel from the real device
_rydberg_channel = AnalogDevice.channels["rydberg_global"]

# VirtualDevice for simulation — same physics, more flexible constraints
DEVICE = VirtualDevice(
    name="MeetingSchedulerSim",
    dimensions=2,
    rydberg_level=70,
    max_atom_num=200,
    min_atom_distance=1.0,
    channel_ids=("rydberg_global",),
    channel_objects=(_rydberg_channel,),
)

# For reference: the real hardware device
HARDWARE_DEVICE = AnalogDevice
