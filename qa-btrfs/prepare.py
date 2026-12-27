"""Transform a verified disposable native fixture, never shipping a storage policy."""
from pathlib import Path

guestpath=Path("work/btrfs-qa/kcm-guest.py")
guest=guestpath.read_text()
needle="    fast_switch(icon)\n"
assert guest.count(needle)==1
guest=guest.replace(needle,'''    # Disposable PR29 fixture, exact QA DMI and marker. Only the two empty
    # test accounts created by this VM are removed, never users' own homes.
    assert (inbox/"btrfs-native-mode").is_file()
    assert Path("/sys/class/dmi/id/product_name").read_text().strip()=="TUXOS-CI"
    assert {str(row[0]) for row in home.ListHomes(timeout=10)}=={"astronaut","kcmtest"}
    assert {p.name for p in Path("/home").glob("*.home")}=={"astronaut.home","kcmtest.home"}
    names=("astronaut","kcmtest","qathird")
    initial,_=wait_until(lambda:graphical("astronaut"),"bootstrap QA admin")
    subprocess.run(["loginctl","terminate-session",initial],check=True)
    wait_until(lambda:not process_ids("astronaut","plasmashell"),"bootstrap logout")
    for name in names[:2]:
        wait_home_inactive(name)
        home.RemoveHome(name,timeout=180)
        wait_until(lambda:not Path("/home/"+name+".home").exists(),"disposable bootstrap removed")
    assert not home.ListHomes(timeout=10)
    # Employ documented standard homed defaults explicitly. Active LUKS
    # files remain fully allocated; offline discard only after logout.
    for name,label,value,admin in (("astronaut","Astronaut",values[0],True),
                                  ("kcmtest","Cosmonaut",values[2],False),
                                  ("qathird","Orion",values[1],False)):
        hashed=subprocess.check_output(["mkpasswd","--method=yescrypt","--stdin"],
                                       input=value+b"\\n").decode().strip()
        assert hashed.startswith("$y$")
        record=dict(userName=name,realName=label,storage="luks",fileSystemType="btrfs",
                    autoResizeMode="shrink-and-grow",rebalanceWeight=100,
                    luksDiscard=False,luksOfflineDiscard=True,disposition="regular",
                    privileged={"hashedPassword":[hashed]},
                    secret={"password":[value.decode("ascii")]})
        if admin: record["memberOf"]=["sudo"]
        home.CreateHome(json.dumps(record),timeout=600)
        del hashed,record
        if os.path.ismount("/home/"+name):
            home.DeactivateHome(name,timeout=180)
        wait_home_inactive(name)
        subprocess.run(["/usr/lib/tuxos/verify-home","/home/"+name+".home"],check=True)
    def sample(label):
        v=os.statvfs("/home")
        info={"backing_free":v.f_bavail*v.f_frsize}
        for n in names:
            st=Path("/home/"+n+".home").stat()
            item={"logical":st.st_size,"physical":st.st_blocks*512}
            if os.path.ismount("/home/"+n):
                fs=subprocess.check_output(["findmnt","-rnM","/home/"+n,"-o","FSTYPE"],text=True).strip()
                assert fs=="btrfs"
                x=os.statvfs("/home/"+n)
                item["free"]=x.f_bavail*x.f_frsize
                assert st.st_blocks*512>=st.st_size,"Active LUKS image is sparse"
            info[n]=item
        print("QA_BTRFS_SAMPLE",label,json.dumps(info,sort_keys=True),flush=True)
        return info
    def rebalance(label):
        sample(label+"-before")
        subprocess.run(["homectl","rebalance"],check=True,timeout=180)
        return sample(label+"-after")
    checks={}
    def place(name):
        inspect_desktop(name)
        session_command(name,"sh","-ec",
            'umask 077; dd if=/dev/urandom of="$HOME/.qa-btrfs-data" bs=1M count=64 status=none conv=fsync; fallocate -l 512M "$HOME/.qa-btrfs-pressure"; sync')
        checks[name]=session_command(name,"sha256sum","/home/"+name+"/.qa-btrfs-data").stdout.strip().split()[0]
    def check(name):
        assert session_command(name,"sha256sum","/home/"+name+"/.qa-btrfs-data").stdout.strip().split()[0]==checks[name]
        assert session_command(name,"stat","-c","%s","/home/"+name+"/.qa-btrfs-pressure").stdout.strip()==str(512*1024**2)
    def logout(name,sid):
        subprocess.run(["loginctl","terminate-session",sid],check=True)
        wait_until(lambda:not process_ids(name,"plasmashell"),name+" logout")
        wait_home_inactive(name)
    sample("all-inactive")
    # Refresh the actual greeter after recreating test identities. No PAM
    # or authorization override; every login remains interactive.
    subprocess.run(["systemctl","restart","plasmalogin.service"],check=True)
    normal,nshell=login_marker("NORMAL","kcmtest")
    place("kcmtest")
    wait_fresh_login_handoff("kcmtest")
    sample("normal-alone")
    switch_screen("kcmtest",normal)
    admin,ashell=login_marker("ADMIN","astronaut")
    place("astronaut")
    assert process_ids("kcmtest","plasmashell")==nshell and session_property(normal,"LockedHint")=="yes"
    check_other_home("astronaut","kcmtest")
    check_other_home("kcmtest","astronaut")
    rebalance("two-active-normal-first")
    check("kcmtest")
    check("astronaut")
    print("QA_BTRFS_NORMAL_TO_ADMIN",flush=True)
    wait_fresh_login_handoff("astronaut")
    switch_screen("astronaut",admin)
    third,tshell=login_marker("THIRD","qathird")
    place("qathird")
    assert process_ids("astronaut","plasmashell")==ashell
    assert process_ids("kcmtest","plasmashell")==nshell
    rebalance("three-active-pressured")
    for name in names: check(name)
    check_other_home("qathird","astronaut")
    check_other_home("qathird","kcmtest")
    print("QA_BTRFS_THREE_SESSIONS_PRESSURE",flush=True)
    wait_fresh_login_handoff("qathird")
    switch_screen("qathird",third)
    returned,shell=login_marker("ADMIN_RETURN","astronaut")
    assert returned==admin and shell==ashell
    logout("qathird",third)
    logout("kcmtest",normal)
    check("astronaut")
    rebalance("admin-alone")
    # Different fresh login order: existing administrator remains active,
    # a new normal session opens and data stays intact across resizing.
    switch_screen("astronaut",admin)
    normal2,nshell2=login_marker("NORMAL_FRESH","kcmtest")
    assert normal2!=normal
    inspect_desktop("kcmtest")
    check("kcmtest")
    assert process_ids("astronaut","plasmashell")==ashell
    rebalance("two-active-admin-first")
    check("astronaut")
    check("kcmtest")
    wait_fresh_login_handoff("kcmtest")
    switch_screen("kcmtest",normal2)
    returned,shell=login_marker("ADMIN_REUSE","astronaut")
    assert returned==admin and shell==ashell and process_ids("kcmtest","plasmashell")==nshell2
    logout("kcmtest",normal2)
    # Check third account after a real close and re-open too.
    switch_screen("astronaut",admin)
    third2,_=login_marker("THIRD_FRESH","qathird")
    assert third2!=third
    inspect_desktop("qathird")
    check("qathird")
    check("astronaut")
    rebalance("third-reopened")
    print("QA_BTRFS_ADMIN_TO_NORMAL",flush=True)
    print("QA_BTRFS_INTEGRITY_AND_ISOLATION",flush=True)
    logout("qathird",third2)
    logout("astronaut",admin)
    sample("all-inactive-final")
    assert not any(os.path.ismount("/home/"+n) for n in names)
    print("QA_BTRFS_COMPLETE",flush=True)
    while True: time.sleep(1)
''')
guestpath.write_text(guest)
hostpath=Path("tests/boot.py")
host=hostpath.read_text()
needle='switch_targets = (("NORMAL", "Cosmonaut", test_credentials[1]),'
assert host.count(needle)==1
host=host.replace(needle,'''switch_targets = (("THIRD", "Orion", test_credentials[0]),
                                          ("THIRD_FRESH", "Orion", test_credentials[0]),
                                          ("NORMAL", "Cosmonaut", test_credentials[1]),''')
needle='                        if "QA_KCM_RUNTIME" in output:\n                            break\n'
assert host.count(needle)==1
host=host.replace(needle,'''                        if "QA_BTRFS_COMPLETE" in output:
                            assert all(marker in output for marker in ("QA_BTRFS_NORMAL_TO_ADMIN",
                                "QA_BTRFS_THREE_SESSIONS_PRESSURE","QA_BTRFS_ADMIN_TO_NORMAL",
                                "QA_BTRFS_INTEGRITY_AND_ISOLATION"))
                            for line in output.splitlines():
                                if line.startswith("QA_BTRFS_"):
                                    print(line,flush=True)
                            assert authorized
                            sys.exit(0)
'''+needle)
# Increase only this dedicated QA lifecycle's deadline for three resize
# operations plus actual repeated graphical login, never any product timeout.
needle="deadline = time.monotonic()+1350"
assert host.count(needle)==1
host=host.replace(needle,"deadline = time.monotonic()+1600")
hostpath.write_text(host)
