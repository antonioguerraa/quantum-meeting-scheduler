"""Quantum visualization API endpoint."""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(prefix="/api/quantum", tags=["quantum"])


@router.get("/info")
async def quantum_info():
    """Return information about the quantum setup."""
    from app.quantum.device import DEVICE

    return {
        "device": DEVICE.name,
        "max_atom_num": DEVICE.max_atom_num,
        "min_atom_distance": DEVICE.min_atom_distance,
        "rydberg_blockade_radius": DEVICE.rydberg_blockade_radius(1.0),
        "channels": list(DEVICE.channel_ids),
        "backend": "QutipEmulator (local simulation)",
    }
