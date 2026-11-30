"""Pinned minimum category for the two registered claims."""
from types import MappingProxyType
CATEGORIES=MappingProxyType({"DIY-D1-002":"software","DIY-S1-002":"sustainability"})
# S1 is an executable accounting fixture as well as a sustainability claim.
# Retain software execution in addition to the existing sustainability minimum.
EXTRA=MappingProxyType({"DIY-D1-002":frozenset(),"DIY-S1-002":frozenset({"software_execution"})})
def check(claim_id,app):
    if type(claim_id) is not str or claim_id not in CATEGORIES:raise ValueError("unknown registered claim category")
    if app["category"]!=CATEGORIES[claim_id]:raise ValueError("registered claim category mismatch")
    if not EXTRA[claim_id].issubset(app["required_axes"]):raise ValueError("registered claim mandatory software execution omitted")
