import json
from lifeos import jobcontract
from lifeos.mcp import handle


def request(home, contract, review=None):
    args = {"contract": contract}
    if review is not None:
        args["review"] = review
    return handle(home, dict(jsonrpc="2.0", id=1, method="tools/call",
                             params=dict(name="lifeos_job_contract", arguments=args)))


CONTRACT = dict(task="T-demo", spec="Prove a load does not double-count.", writer="builder",
                context=["tests/fixtures/orders.csv"], output="tests/test_orders.py",
                acceptance=["Repeated loads retain one row per order."])


def test_contract_and_independent_review(tmp_path):
    result = request(tmp_path, CONTRACT)["result"]
    packet = json.loads(result["content"][0]["text"])
    assert packet["status"] == "awaiting_review"
    assert packet["contract"]["context"] == CONTRACT["context"]
    review = dict(contract_sha256=packet["contract_sha256"], reviewer="checker",
                  rows=[dict(criterion=1, outcome="pass", kind="test",
                             evidence="Reproduced: second load retained exactly two rows.")])
    result = request(tmp_path, CONTRACT, review)["result"]
    assert json.loads(result["content"][0]["text"])["status"] == "review_reports_pass"
    review["reviewer"] = "BuIlDeR"
    assert request(tmp_path, CONTRACT, review)["result"]["isError"]
    review["reviewer"] = "checker"
    assert request(tmp_path, dict(CONTRACT, spec="Changed"), review)["result"]["isError"]
    assert not list(tmp_path.iterdir())


def test_unsafe_references_are_rejected(tmp_path):
    for name in ["../secret.md", "C:/file.md", "/home/file.md", ".git/config",
                 "tests/.env", "tests/file:alternate.txt", "tests/foo/../../a.md"]:
        assert request(tmp_path, dict(CONTRACT, context=[name]))["result"]["isError"]


def test_failure_requires_evidence_and_unreviewed_work_stays_pending(tmp_path):
    result = request(tmp_path, CONTRACT)["result"]
    packet = json.loads(result["content"][0]["text"])
    review = dict(contract_sha256=packet["contract_sha256"], reviewer="checker", rows=[])
    result = request(tmp_path, CONTRACT, review)["result"]
    assert json.loads(result["content"][0]["text"])["status"] == "review_incomplete"
    row = dict(criterion=1, outcome="fail", kind="limitation", evidence="I prefer a different design.")
    review["rows"] = [row]
    assert request(tmp_path, CONTRACT, review)["result"]["isError"]
    row.update(kind="counterexample", evidence="A repeated order produced two rows in the result.")
    result = request(tmp_path, CONTRACT, review)["result"]
    assert json.loads(result["content"][0]["text"])["status"] == "review_reports_failure"



def test_canonical_digest_ignores_dictionary_order():
    first = jobcontract.packet(CONTRACT)
    second = jobcontract.packet(dict(reversed(list(CONTRACT.items()))))
    assert first["contract_sha256"] == second["contract_sha256"]
