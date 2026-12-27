"""Synthetic cross-language Worker attestation/bridge tests. No real secrets/network."""
import datetime as dt
import hashlib
import hmac
import json
from pathlib import Path
import shutil
import subprocess

import pytest
from lifeos import beyondbridge, beyond

SYNTHETIC_ATTESTATION_KEY="synthetic-signing-secret-0123456789-abcdefgh"
NOW=dt.datetime(2027,1,4,10,tzinfo=dt.timezone.utc)
ROOT=Path(__file__).resolve().parents[1]


def signed(command="/beyond", audience="42", issued=None):
    row={"version":1,"audience":audience,"command":command,"update_id":17,"issued_at":int(NOW.timestamp()) if issued is None else issued}
    msg=f"bw-attest-v1\n{row['audience']}\n{row['update_id']}\n{row['issued_at']}\n{row['command']}".encode()
    return {**row,"proof":hmac.new(SYNTHETIC_ATTESTATION_KEY.encode(),msg,hashlib.sha256).hexdigest()}


def test_attestation_strict_scope_and_time():
    p=signed();assert beyondbridge.verify(json.dumps(p),SYNTHETIC_ATTESTATION_KEY,42,NOW)=="/beyond"
    for bad in [p|{"command":"/bw2:"+"a"*24+":done"},p|{"audience":"44"},p|{"proof":"f"*64},p|{"sender_id":42},signed(issued=int(NOW.timestamp())-901),signed(issued=int(NOW.timestamp())+31),signed(command="/invite")]:
        with pytest.raises(ValueError):beyondbridge.verify(json.dumps(bad),SYNTHETIC_ATTESTATION_KEY,42,NOW)
    with pytest.raises(ValueError):beyondbridge.verify(json.dumps(p),"wrong-secret-0123456789",42,NOW)
    with pytest.raises(ValueError):beyondbridge.verify(json.dumps(p),SYNTHETIC_ATTESTATION_KEY,43,NOW)
    with pytest.raises(ValueError):beyondbridge.verify('{"version":1,"version":1}',SYNTHETIC_ATTESTATION_KEY,42,NOW)


@pytest.mark.skipif(shutil.which("node") is None, reason="Node is required for cross-language proof")
def test_actual_worker_signature_matches_python():
    command="/bw2:"+"a"*24+":skipped"
    script=f"import {{beyondAttestation}} from './integrations/telegram-worker.js'; console.log(JSON.stringify(await beyondAttestation({json.dumps(command)},17,{int(NOW.timestamp())},'42',{json.dumps(SYNTHETIC_ATTESTATION_KEY)})));"
    result=subprocess.check_output(["node","--input-type=module","-e",script],cwd=ROOT,text=True,encoding="utf-8",timeout=10)
    assert beyondbridge.verify(result,SYNTHETIC_ATTESTATION_KEY,42,NOW)==command


def test_bridge_never_converts_unverified_dispatch_to_owner(tmp_path):
    from test_beyondsync import ready
    t=ready(tmp_path)
    class Api:
        def __init__(self):self.messages=[]
        def send(self,message,buttons=None):self.messages.append((message,buttons))
    api=Api()
    with pytest.raises(ValueError):beyondbridge.dispatch_verified(json.dumps(signed()|{"proof":"f"*64}),SYNTHETIC_ATTESTATION_KEY,42,api,t,NOW)
    assert api.messages==[] and t.rows==[]
    assert beyondbridge.dispatch_verified(json.dumps(signed()),SYNTHETIC_ATTESTATION_KEY,42,api,t,NOW)
    callback_choice=api.messages[-1][1][0][1]
    att=json.dumps(signed("/"+callback_choice))
    assert beyondbridge.dispatch_verified(att,SYNTHETIC_ATTESTATION_KEY,42,api,t,NOW)
    assert "queued, awaiting Cockpit confirmation" in api.messages[-1][0]
    assert beyond.snapshot(tmp_path,NOW)["quest"] is None
    assert beyondbridge.dispatch_verified(att,SYNTHETIC_ATTESTATION_KEY,42,api,t,NOW)
    assert len(t.rows)==1
