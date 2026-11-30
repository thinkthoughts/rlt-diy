"""Separate evidence status, review decision, applicability and acceptance."""
from types import MappingProxyType
REVIEW=("PASS","FAIL","PENDING")
CLASSIFICATIONS=("REQUIRED","DEFERRED","INAPPLICABLE")
SPEC=("PENDING","REPORTED_PASS","SCOPED_PASS","FAIL","UNSUPPORTED","NOT_APPLICABLE")
REPORTED=MappingProxyType({"PASS":"REPORTED_PASS","FAIL":"FAIL","PENDING":"PENDING"})
def describe(rows,app,dissent):
    classifications={}
    for key,label in (("required_axes","REQUIRED"),("deferred_axes","DEFERRED"),("inapplicable_axes","INAPPLICABLE")):
        for axis in app[key]:
            if axis in classifications:raise ValueError("duplicate applicability axis")
            classifications[axis]=label
    if set(classifications)!=set(rows):raise ValueError("applicability axis mismatch")
    retained={d["axis"] for d in dissent}
    result={}
    for axis,row in sorted(rows.items()):
        status="FAIL" if row["fail"] or axis in retained else "REPORTED_PASS" if row["pass"] else "PENDING"
        result[axis]={"applicability":classifications[axis],"reported_evidence_status":status,
                      "semantic_status_verified":False,"key_quorum_met":row["pass"]>=row["quorum"]}
    return result
