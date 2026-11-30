"""Byte integrity for every anchored policy reference, independent of votes."""
import hashlib
def verify_inventory(evidence,read):
    # The caller has already validated digest syntax, axis inventory and list bounds.
    # Deduplicate across axes; preserve per-axis counts and total reference count.
    seen=set()
    for axis,refs in sorted(evidence.items()):
        for h in refs:
            if h in seen:continue
            try:raw=read(h+".evidence")
            except FileNotFoundError as e:raise ValueError("policy evidence missing: "+h) from e
            if hashlib.sha256(raw).hexdigest()!=h:raise ValueError("policy evidence bytes mismatch: "+h)
            seen.add(h)
    return {"axes":len(evidence),"references":sum(map(len,evidence.values())),"unique_objects":len(seen),"per_axis":{a:len(refs) for a,refs in sorted(evidence.items())}}
