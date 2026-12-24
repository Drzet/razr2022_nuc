#!/usr/bin/env python3
"""Play a short local clip in an isolated Firefox/Vivaldi profile and collect evidence."""
import argparse
import http.server
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import tempfile
import threading
import time
from decode import battery

PAGE = """<!doctype html><meta charset=utf-8><title>Oneli decoder test</title>
<video id=vid muted playsinline src="/clip" width=1280></video><canvas id=cv width=64 height=36 hidden></canvas>
<script>
const v=document.querySelector('#vid'), ctx=document.querySelector('#cv').getContext('2d',{willReadFrequently:true});
const gl=document.createElement('canvas').getContext('webgl'), gx=gl&&gl.getExtension('WEBGL_debug_renderer_info');
let samples={}, stats={renderer:gl?gl.getParameter(gx?gx.UNMASKED_RENDERER_WEBGL:gl.RENDERER):'no WebGL'}, error=null, finished=false, stage='load';
const timer=(p,ms,what)=>Promise.race([p,new Promise((_,r)=>setTimeout(()=>r(what+' timed out'),ms))]);
const once=n=>new Promise((r,x)=>{v.addEventListener(n,r,{once:true});v.addEventListener('error',()=>x(v.error?.message),{once:true})});
async function done(reason){
  if(finished)return;finished=true;
  await fetch('/report',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({
    reason,error,stage,width:v.videoWidth,height:v.videoHeight,samples,...stats})});
}
async function main(){
  await timer(new Promise(r=>v.readyState>3?r():v.addEventListener('canplaythrough',r,{once:true})),8000,'load');
  // 1. Plain playback. Nothing is read back, so dropped frames are the browser's own.
  stage='play'; await fetch('/mark?start'); const t0=performance.now(), end=once('ended'); await v.play(); await timer(end,15000,'playback');
  stats.seconds=(performance.now()-t0)/1000; await fetch('/mark?end');
  const q=v.getVideoPlaybackQuality(); stats.total=q.totalVideoFrames; stats.dropped=q.droppedVideoFrames;
  // 2. Paused stills at fixed times, compared between software and hardware.
  for(const t of [0.505,1.255,2.005,2.755,3.505,4.255]){
    if(t>=v.duration)break;
    stage='seek '+t; const s=once('seeked'); let m=new Promise(r=>v.requestVideoFrameCallback((n,d)=>r(d.mediaTime)));
    v.currentTime=t; await timer(s,5000,stage); const at=await timer(m,5000,stage+' frame'); await new Promise(r=>setTimeout(r,250));
    ctx.drawImage(v,0,0,64,36); const p=ctx.getImageData(0,0,64,36).data;
    samples[at.toFixed(3)]=Array.from(p.filter((_,i)=>i%4!==3));
  }
  stage='end';
}
main().then(()=>done('ended')).catch(e=>{error=String(e);done('error')});
</script>"""

def busy():
    """Busy CPU seconds of the whole phone since boot."""
    f = [int(x) for x in Path("/proc/stat").read_text().splitlines()[0].split()[1:9]]
    return (sum(f) - f[3] - f[4]) / os.sysconf("SC_CLK_TCK")

def check(clip, out, executable, family, hardware, prefs=()):
    event = threading.Event()
    result = {}
    marks = {}
    def handler_factory():
        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path == "/":
                    page = PAGE.encode()
                    self.send_response(200)
                    self.send_header("Content-Type","text/html")
                    self.send_header("Content-Length",str(len(page)))
                    self.end_headers(); self.wfile.write(page)
                    return
                if self.path.startswith("/mark?"):
                    marks[self.path[6:]] = busy()
                    self.send_response(204);self.end_headers();return
                if self.path != "/clip":
                    self.send_error(404); return
                size=clip.stat().st_size
                start,end=0,size-1
                rng=self.headers.get("Range")
                if rng:
                    m=re.fullmatch(r"bytes=(\d+)-(\d*)",rng)
                    if not m:
                        self.send_error(416);return
                    start=int(m[1]);end=min(size-1,int(m[2])) if m[2] else size-1
                    if start>end:
                        self.send_error(416);return
                self.send_response(206 if rng else 200)
                self.send_header("Content-Type","video/webm" if clip.suffix==".webm" else "video/mp4")
                self.send_header("Accept-Ranges","bytes")
                self.send_header("Content-Length",str(end-start+1))
                if rng:self.send_header("Content-Range",f"bytes {start}-{end}/{size}")
                self.end_headers()
                with clip.open("rb") as f:
                    f.seek(start);remaining=end-start+1
                    while remaining:
                        data=f.read(min(65536,remaining))
                        if not data:break
                        self.wfile.write(data);remaining-=len(data)
            def do_POST(self):
                if self.path!="/report" or self.headers.get("Origin")!=f"http://127.0.0.1:{self.server.server_port}":
                    self.send_error(403);return
                n=int(self.headers.get("Content-Length","0"))
                if not 0<n<=8_000_000:
                    self.send_error(413);return
                try: result.update(json.loads(self.rfile.read(n)))
                except (ValueError,TypeError):
                    self.send_error(400);return
                event.set();self.send_response(204);self.end_headers()
            def log_message(self,*args):pass
            def handle(self):
                try: super().handle()
                except (ConnectionResetError, BrokenPipeError): pass
        return Handler
    with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler_factory()) as server, tempfile.TemporaryDirectory(prefix="oneli-browser-") as profile:
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        url=f"http://127.0.0.1:{server.server_port}/"
        env=dict(os.environ,LIBVA_DRIVER_NAME="msm",V4L2VA_LOG="1")
        if family=="firefox":
            env.update(MOZ_LOG="PlatformDecoderModule:5"+("," + os.environ["ONELI_MOZ_LOG"] if "ONELI_MOZ_LOG" in os.environ else "")+(",FFmpegVideo:5,Dmabuf:4" if prefs or "ONELI_MOZ_VERBOSE" in os.environ else ""),MOZ_ENABLE_WAYLAND="1")
            Path(profile,"user.js").write_text(
                'user_pref("media.hardware-video-decoding.force-enabled", '+str(hardware).lower()+');\n'
                'user_pref("media.hardware-video-decoding.enabled", '+str(hardware).lower()+');\n'
                'user_pref("media.ffmpeg.vaapi.enabled", '+str(hardware).lower()+');\n'
                'user_pref("browser.shell.checkDefaultBrowser", false);\n'+
                "".join('user_pref("%s", %s);\n' % tuple(x.split("=", 1)) for x in prefs))
            cmd=[executable,"--no-remote","--profile",profile,url]
        else:
            cmd=[executable,"--user-data-dir="+profile,"--no-first-run","--ozone-platform=wayland",
                 "--enable-logging=stderr","--vmodule=vaapi*=2,*video_decoder*=2"]
            if hardware:
                cmd+=["--enable-features=VaapiVideoDecoder,VaapiIgnoreDriverChecks,AcceleratedVideoDecodeLinuxGL,AcceleratedVideoDecodeLinuxZeroCopyGL"]
            else:cmd+=["--disable-accelerated-video-decode"]
            cmd+=[url]
        log=out/"browser.log"
        with log.open("wb") as f:
            p=subprocess.Popen(cmd,env=env,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
            try:
                event.wait(60)
            finally:
                if p.poll() is None:
                    os.killpg(p.pid,signal.SIGTERM)
                    try:p.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        os.killpg(p.pid,signal.SIGKILL);p.wait()
        server.shutdown()
    text=log.read_text(errors="replace")
    result["command"]=cmd
    result["bridge_started_capture"]="Started CAPTURE streaming" in text
    result["bridge_decoder_open"]="Opened V4L2 device:" in text and "Iris Decoder" in text
    result["bridge_pictures"]=text.count("Oneli: decoded CAPTURE picture")
    result["hardware_trace"]=result["bridge_started_capture"] and result["bridge_decoder_open"] and result["bridge_pictures"] > 0
    if "start" in marks and "end" in marks:
        result["cpu_busy_seconds"] = round(marks["end"] - marks["start"], 2)
    result["battery_after_c"]=battery()
    (out/"result.json").write_text(json.dumps(result,indent=2))
    return result

def main():
    a=argparse.ArgumentParser()
    a.add_argument("clip",type=Path);a.add_argument("out",type=Path)
    a.add_argument("--browser",choices=["firefox","vivaldi"],required=True)
    a.add_argument("--executable")
    a.add_argument("--pref",action="append",default=[],help="extra Firefox pref, name=value, both runs")
    args=a.parse_args()
    clip=args.clip.resolve(strict=True)
    if clip.suffix not in (".mp4",".webm"):raise SystemExit("Use short MP4 or WebM")
    meta=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","json",str(clip)],timeout=5))
    if not 0<float(meta["format"]["duration"])<=8:raise SystemExit("Clip must be <=8 seconds")
    executable=args.executable or next((p for n in (["firefox-esr","firefox"] if args.browser=="firefox" else ["vivaldi-stable","vivaldi"]) if (p:=shutil.which(n))),None)
    if not executable:raise SystemExit("Browser executable missing")
    out=args.out.resolve();out.mkdir()
    runs={}
    blocker = None
    for mode in ("software","hardware"):
        t=battery()
        if t is None or t>=40:
            blocker = "Battery unavailable or >=40 C before " + mode
            break
        dest=out/mode;dest.mkdir()
        runs[mode]=check(clip,dest,executable,args.browser,mode=="hardware",args.pref)
        run = runs[mode]
        if run.get("reason") != "ended" or not run.get("samples"):
            blocker = mode + " playback incomplete or no rendered samples"
            break
        if mode == "software" and (run["bridge_pictures"] or run["bridge_started_capture"]):
            blocker = "Software control used the bridge"
            break
        if mode == "hardware" and not run["hardware_trace"]:
            blocker = "Missing Iris hardware playback trace"
            break
        time.sleep(3)
    sw=runs.get("software",{});hw=runs.get("hardware",{})
    a,b=sw.get("samples",{}),hw.get("samples",{})
    common=sorted(a.keys() & b.keys())
    errors=[sum(abs(x-y) for x,y in zip(a[k],b[k]))/len(a[k]) for k in common if len(a[k])==len(b[k])==6912]
    if not errors and not blocker:
        blocker = "No comparable rendered timestamps"
    comparison={"matched_timestamps":len(errors),"mean_absolute_rgb_error":sum(errors)/len(errors) if errors else None,
                "software_finished":sw.get("reason")=="ended","hardware_finished":hw.get("reason")=="ended",
                "software_bridge_active":sw.get("hardware_trace"),"hardware_bridge_active":hw.get("hardware_trace"),
                "software_dropped":sw.get("dropped"),"hardware_dropped":hw.get("dropped"),
                "blocker":blocker, "status":"incomplete" if blocker else "compare rendered samples before acceptance"}
    (out/"comparison.json").write_text(json.dumps(comparison,indent=2))
    if blocker:
        raise SystemExit(blocker)
if __name__=="__main__":main()
