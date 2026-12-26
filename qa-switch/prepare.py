from pathlib import Path
path=Path("work/fast-switch-qa/kcm-guest.py")
source=path.read_text()
needle='def login_marker(label, name):'
assert source.count(needle)==1
source=source.replace(needle,'''def diagnostic(name, stage):
    # Only the disposable account's public NSS path, mount/state and exact
    # allowlisted process environment keys. Never dump user records or secrets.
    import pwd
    record=pwd.getpwnam(name)
    states={str(row[0]):str(row[2]) for row in home.ListHomes(timeout=5)}
    print("QA_DIAG_HOME", stage, name, "uid="+str(record.pw_uid),
          "NSS_HOME="+record.pw_dir, "homed="+states.get(name,"missing"),
          "mounted="+str(os.path.ismount("/home/"+name)), flush=True)
    sid=active_session()
    if sid:
        properties={key:session_property(sid,key) for key in
                    ("Name","User","Type","Class","State","Leader","LockedHint")}
        print("QA_DIAG_SESSION",stage,properties,flush=True)
    for app in ("plasmashell","ksmserver","kwin_wayland","startplasma-wayland","kded6","systemd"):
        for pid in process_ids(name,app):
            try:
                env=dict(x.split(b"=",1) for x in Path(f"/proc/{pid}/environ").read_bytes().split(bytes(1)) if b"=" in x)
                print("QA_DIAG_ENV",stage,name,app,
                      "HOME="+os.fsdecode(env.get(b"HOME",b"")),
                      "XDG_CONFIG_HOME="+os.fsdecode(env.get(b"XDG_CONFIG_HOME",b"")),flush=True)
            except (OSError,ValueError):
                pass
    result=session_command(name,"systemctl","--user","show-environment",check=False)
    if result.returncode==0:
        env=dict(line.split("=",1) for line in result.stdout.splitlines() if "=" in line)
        print("QA_DIAG_MANAGER",stage,name,"HOME="+env.get("HOME",""),
              "XDG_CONFIG_HOME="+env.get("XDG_CONFIG_HOME",""),flush=True)
    if stage=="timeout":
        result=subprocess.run(["journalctl","-b","-u","plasmalogin.service","-u","systemd-homed.service",
                               "-u","user@"+str(record.pw_uid)+".service","--no-pager","-o","cat",
                               "--grep=HOME|home area|[Hh]ome.*(activated|acquired|inactive|mounted|failed|Failed)|[Ff]ailed.*(acquire|activate|lookup|mount|NSS)|pam_systemd_home|ksmserverrc"],
                              capture_output=True,text=True,check=False,timeout=30)
        # Logs are narrowed to specific diagnostics. Drop any line discussing
        # credentials or high-entropy tokens entirely, rather than dump them.
        for line in result.stdout.splitlines()[-80:]:
            if not re.search(r"password|secret|token|credential|identity|hash",line,re.I):
                print("QA_DIAG_JOURNAL",line,flush=True)
    return


'''+needle)
source=source.replace('    print("QA_SWITCH_LOGIN_" + label, flush=True)\n','    print("QA_SWITCH_LOGIN_" + label, flush=True)\n    diagnostic(name, "before")\n    snapshot=False\n',1)
source=source.replace('                report_seat("waiting-" + label)\n','                report_seat("waiting-" + label)\n                if not snapshot and active_session() and session_property(active_session(),"Name")==name:\n                    diagnostic(name,"active"); snapshot=True\n',1)
source=source.replace('    raise RuntimeError("Fast-switch test timed out: " + name + " graphical login")','    diagnostic(name,"timeout")\n    raise RuntimeError("Fast-switch test timed out: " + name + " graphical login")',1)
# re must be available to the narrow journal filter.
if "\nimport re\n" not in source:
    source="import re\n"+source
path.write_text(source)
