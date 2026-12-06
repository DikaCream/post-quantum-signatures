"""Deploy verifiers on a local anvil (Prague rules, EIP-7623 active) and measure a real
verify(...) transaction per signature. Prints JSON rows."""
import json, subprocess, sys
RPC = "http://127.0.0.1:8547"
PK = "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80"  # anvil default dev key #0 (public test key)
def cast(*a):
    return subprocess.run(["cast", *a, "--rpc-url", RPC], capture_output=True, text=True, check=True).stdout.strip()
def deploy(name):
    bc = json.load(open(f"out/{name.split("=")[0]}.sol/{name.split("=")[-1]}.json"))["bytecode"]["object"]
    r = json.loads(subprocess.run(["cast", "send", "--rpc-url", RPC, "--private-key", PK, "--create", bc, "--json"], capture_output=True, text=True, check=True).stdout)
    return r["contractAddress"]
def calldata(s):
    return cast("calldata", "verify(bytes32,bytes32,bytes32,bytes)", s["pkSeed"], s["pkRoot"], s["message"], s["sig"]) if False else \
        subprocess.run(["cast", "calldata", "verify(bytes32,bytes32,bytes32,bytes)", s["pkSeed"], s["pkRoot"], s["message"], s["sig"]], capture_output=True, text=True, check=True).stdout.strip()
def run(contract, sigfile):
    s = json.load(open(sigfile)); addr = deploy(contract); cd = calldata(s)
    ok = subprocess.run(["cast", "call", "--rpc-url", RPC, addr, cd], capture_output=True, text=True, check=True).stdout.strip()
    r = json.loads(subprocess.run(["cast", "send", "--rpc-url", RPC, "--private-key", PK, addr, cd, "--gas-limit", "3000000", "--json"], capture_output=True, text=True, check=True).stdout)
    b = bytes.fromhex(cd[2:]); z = b.count(0); nz = len(b) - z
    std = 4 * z + 16 * nz; floor = 10 * (z + 4 * nz)
    used = int(r["gasUsed"], 16)
    import urllib.request
    req = urllib.request.Request(RPC, data=json.dumps({"jsonrpc":"2.0","id":1,"method":"debug_traceTransaction","params":[r["transactionHash"], {"disableStack":True,"disableMemory":True,"disableStorage":True}]}).encode(), headers={"Content-Type":"application/json"})
    tr = json.loads(urllib.request.urlopen(req).read())["result"]
    logs = tr["structLogs"]
    import gzip, os; os.makedirs("traces", exist_ok=True)
    with gzip.open(f"traces/{contract.split('=')[0]}__{os.path.basename(sigfile)[:-5]}.jsonl.gz", "wt") as fh:
        for x in logs: fh.write(json.dumps([x["pc"], x["op"], x["gas"], x["gasCost"], x["depth"]]) + "\n")
    exec_gas = logs[0]["gas"] - (logs[-1]["gas"] - logs[-1]["gasCost"])
    sig = bytes.fromhex(s["sig"][2:])
    return dict(contract=contract, sig=sigfile, valid=ok.endswith("1"), status=r["status"], gasUsed=used,
                calldata_bytes=len(b), calldata_zero=z, std_calldata=std, floor_calldata=floor,
                exec_gas=exec_gas, keccak_ops=sum(1 for x in logs if x["op"] in ("KECCAK256","SHA3")), trace_steps=len(logs), exec_derived=used - 21000 - std, floor_binds=(21000 + floor >= 21000 + std + exec_gas), tx_check=(used == max(21000 + std + exec_gas, 21000 + floor)), sig_bytes=len(sig), sig_zero=sig.count(0))
if __name__ == "__main__":
    for pair in sys.argv[1:]:
        c, f = pair.split(":"); print(json.dumps(run(c, f)))
