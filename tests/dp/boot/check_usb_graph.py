#!/usr/bin/env python3
"""Read actual compiled disposable FDT, including reciprocal graph and USB2 invariants."""
import subprocess as s,sys,pathlib,shutil,tempfile
p=pathlib.Path(sys.argv[1])
def get(n,k,t="x"):
 return s.check_output(["fdtget","-t",t,str(p),n,k],text=True).strip()
def cells(n,k):return [int(v,16) for v in get(n,k).split()]
def ph(n):return cells(n,"phandle")[0]
def absent(n,k):
 assert s.run(["fdtget",str(p),n,k],capture_output=True).returncode!=0,(n,k)
def check():
 g="/pmic-glink"; c=g+"/connector@0/ports"; d="/soc@0/usb@a600000"; q="/soc@0/phy@88e8000"
 r="/soc@0/geniqup@8c0000/i2c@88c000/retimer@30"; pt="/soc@0/geniqup@9c0000/i2c@994000/phy@4f"
 tl="/soc@0/pinctrl@f100000"
 assert get(g,"status","s")=="okay"
 assert cells(g,"orientation-gpios")==[ph(tl),91,0]
 assert cells(r,"enable-gpios")==[ph(tl),19,0]
 assert cells(pt,"reset-gpios")[1:]==[7,1]
 assert get(d,"maximum-speed","s")=="high-speed"
 assert get(d,"role-switch-default-mode","s")=="peripheral"
 assert get(d,"phy-names","s")=="usb2-phy"
 assert cells(d,"phys")==[ph("/soc@0/phy@88e3000")]
 assert get(d,"usb-role-switch")=="" and get(d,"qcom,select-utmi-as-pipe-clk")==""
 absent(d,"dr_mode")
 for a,b in [(c+"/port@0/endpoint",d+"/ports/port@0/endpoint"),(c+"/port@1/endpoint",r+"/ports/port@0/endpoint"),(r+"/ports/port@1/endpoint",q+"/ports/port@0/endpoint")]:
  assert cells(a,"remote-endpoint")==[ph(b)] and cells(b,"remote-endpoint")==[ph(a)],(a,b)
 assert "port@2" not in s.check_output(["fdtget","-l",str(p),r+"/ports"],text=True).split()
 assert get(r,"compatible","s")=="motorola,oneli-ps5169 parade,ps5169"
 assert get(r,"status","s")=="okay" if "status" in s.check_output(["fdtget","-p",str(p),r],text=True).split() else True
 print("PASS compiled HS-only DWC3, GPIO19/91/7, PS5169 and reciprocal endpoints")
check()
with tempfile.TemporaryDirectory() as tmp:
 orig=p
 p=pathlib.Path(tmp)/"bad.dtb";shutil.copyfile(orig,p)
 s.check_call(["fdtput","-t","x",str(p),"/pmic-glink","orientation-gpios","0","5b","0"])
 try:check()
 except AssertionError:print("PASS rejected invalid GPIO provider")
 else:raise AssertionError("negative control unexpectedly passed")
