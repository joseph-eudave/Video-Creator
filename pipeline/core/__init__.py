"""Roadmap v2 pipeline core (M1): topic -> lessons -> languages -> stages.

Entry point: pipeline/vc.py. Each stage is cached by a hash of its inputs, so a
re-run redoes only what changed; GPU stages hold one machine-wide lock.
"""
