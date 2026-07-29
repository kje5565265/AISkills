"""
Try to run a Python file inside a live UE editor via UE's Python Remote Execution.
Usage: python ue_remote_run.py <script_to_run_in_ue.py>
Exits 3 if no editor node responds (remote execution disabled).
"""
import sys, time, importlib.util

REMOTE_PY = r"C:\Program Files\Epic Games\UE_5.7\Engine\Plugins\Experimental\PythonScriptPlugin\Content\Python\remote_execution.py"
script = sys.argv[1] if len(sys.argv) > 1 else r"C:\UE5\AISkills\KimodoRND\tools\ue_import_kimodo.py"

spec = importlib.util.spec_from_file_location("remote_execution", REMOTE_PY)
rexec = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rexec)

r = rexec.RemoteExecution()
r.start()
try:
    for _ in range(20):
        time.sleep(0.5)
        if r.remote_nodes:
            break
    nodes = r.remote_nodes
    print("discovered nodes:", nodes)
    if not nodes:
        print("NO_NODES: remote execution appears disabled in the editor")
        sys.exit(3)
    r.open_command_connection(nodes[0]["node_id"])
    res = r.run_command(script, unattended=True, exec_mode=rexec.MODE_EXEC_FILE, raise_on_failure=False)
    print("success:", res.get("success"))
    print("result:", res.get("result"))
    for o in res.get("output", []):
        print(f"[{o.get('type')}] {o.get('output')}")
finally:
    try:
        r.close_command_connection()
    except Exception:
        pass
    r.stop()
