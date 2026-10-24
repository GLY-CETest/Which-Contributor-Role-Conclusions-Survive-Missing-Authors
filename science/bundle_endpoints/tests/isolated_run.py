#!/usr/bin/env python3
"""QA-only file-access boundary for a standalone endpoint program.

Allows reads from the specified package/certificates and Python runtime;
allows writes only under --out. Network and child processes are forbidden.
"""
import json
import os
from pathlib import Path
import runpy
import sys
import sysconfig

script=Path(sys.argv[1]).resolve()
arguments=sys.argv[2:]


def option(flag):
    return Path(arguments[arguments.index(flag)+1]).resolve() if flag in arguments else None


package=option("--package-root")
out=option("--out")
cert=option("--cert-dir")
assert package is not None and out is not None
runtime={Path(sys.base_prefix).resolve(),Path(sysconfig.get_paths()["stdlib"]).resolve(),
         Path(sysconfig.get_paths()["platstdlib"]).resolve()}
reads=set()


def within(path,root):
    return root is not None and (path==root or root in path.parents)


def audit(event,args):
    if event.startswith("socket.") or event in {"subprocess.Popen","os.system","os.posix_spawn"}:
        raise PermissionError("Network/subprocess forbidden in isolated endpoint QA")
    if event=="open" and isinstance(args[0],(str,bytes,os.PathLike)):
        path=Path(os.fsdecode(args[0])).resolve()
        mode=args[1] or "";flags=args[2] or 0
        writing=any(c in mode for c in "wax+") or bool(flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND))
        if writing:
            if not within(path,out):raise PermissionError("Write outside explicit output directory")
        elif within(path,package):reads.add("package/"+str(path.relative_to(package)))
        elif within(path,cert):reads.add("certificates/"+str(path.relative_to(cert)))
        elif within(path,out):reads.add("output/"+str(path.relative_to(out)))
        elif any(within(path,p) for p in runtime):reads.add("python-runtime/"+path.name)
        else:raise PermissionError("Read outside package, certificates and Python runtime: "+str(path))
    if event in {"os.mkdir","os.remove","os.rmdir","os.chmod"}:
        path=Path(os.fsdecode(args[0])).resolve()
        if not within(path,out):raise PermissionError("Mutation outside output directory")
    if event in {"os.rename","os.link","os.symlink"}:
        raise PermissionError("Unexpected filesystem-link/rename operation")


sys.addaudithook(audit)
sys.argv=[str(script)]+arguments
runpy.run_path(str(script),run_name="__main__")
(out/"FILE_ACCESS_AUDIT.json").write_text(json.dumps({"status":"restricted file-access execution passed",
    "network_and_child_processes_forbidden":True,"writes_outside_output_forbidden":True,
    "read_paths":sorted(reads)},indent=2)+"\n")
