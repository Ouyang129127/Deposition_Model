import csv, json, math, os, re, subprocess, sys, threading, uuid
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from datetime import datetime
from catalog import runs, dist, read, collect

lock = threading.Lock()
# Only configure a standalone sediment runner. V19 always starts priority processing.
runner = os.environ.get("SWMM_SEDIMENT_RUNNER")
def available():
    return bool(runner and Path(runner).is_absolute() and Path(runner).is_file()
                and Path(runner).resolve().name.lower()!="run_v19.py")

ids = set(read(dist / "v19-history.json")["geometry"])
fields = ["year","month","total_water_m3","common_inlet_ss_mg_L"]

def validate(data):
    name = data["name"]
    rows = data["rows"]
    if not isinstance(name,str) or not 1 <= len(name.strip()) <= 60 or not isinstance(rows,list) or not rows :
        raise ValueError("请填写名称和连续月份数据")
    previous=None
    for i,row in enumerate(rows):
        if not isinstance(row,list) or len(row)!=4 or type(row[0])!=int or not 1000<=row[0]<=9999 or type(row[1])!=int or not 1<=row[1]<=12 or not all(type(v) in (float,int) and math.isfinite(v) for v in row) or row[2]<=0 or row[3]<0:
            raise ValueError(f"第 {i+1} 行月份或数值无效")
        current=row[0]*12+row[1]
        if previous is not None and current!=previous+1: raise ValueError("月份须连续")
        previous=current
    return name.strip(),rows

def save(data):
    name,rows=validate(data)
    uid=datetime.now().strftime("%Y%m%d-%H%M%S-")+uuid.uuid4().hex[:8]
    folder=runs/uid
    folder.mkdir(parents=True)
    with (folder/"input.csv").open("w",newline="",encoding="utf8") as stream:
        writer=csv.writer(stream)
        writer.writerow(fields)
        writer.writerows(rows)
    (folder/"request.json").write_text(json.dumps(dict(name=name,rows=rows),ensure_ascii=False),"utf8")
    return uid

def start(uid):
    if not re.fullmatch(r"[0-9]{8}-[0-9]{6}-[a-f0-9]{8}",uid):
        raise ValueError("无效任务")
    folder=runs/uid
    validate(read(folder/"request.json"))
    if not available():
        raise ValueError("淤积模拟服务尚未接入")
    with lock:
        if (folder/"job.json").exists() or (folder/"state").exists():
            raise ValueError("该任务已经提交")
        log=(folder/"simulation.log").open("xb")
        try:
            proc=subprocess.Popen([sys.executable,"-X","utf8","-u",runner,"--input",str(folder/"input.csv"),"--out",str(folder),"--input-kind","user_supplied","--workers","2"],cwd=runs.parent,stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL)
        finally:
            log.close()
    def finish():
        code=proc.wait()
        (folder/"state").write_text(str(code))
    threading.Thread(target=finish,daemon=True).start()

def records():
    folders={p.parent for pattern in ("*/job.json","*/request.json") for p in runs.glob(pattern)}
    for folder in sorted(folders,reverse=True):
        item=dict(name=folder.name,dates=[],status="待计算")
        try:
            if (folder/"request.json").exists():
                req=read(folder/"request.json")
                if not (folder/"simulation.log").exists() and not (folder/"job.json").exists():
                    continue
                item.update(label=req["name"])
            if (folder/"job.json").exists():
                item.update(collect(folder,ids))
                if item["complete"]:
                    yield item
                    continue
                state=read(folder/"job.json")["status"]
                if state=="running": item["status"]="计算中 · "+item["status"]
                if state=="failed_or_interrupted": item["status"]="计算中断 · "+item["status"]
            elif (folder/"simulation.log").exists():
                item["status"]="正在启动"
            if (folder/"state").exists() and (folder/"state").read_text()!="0":
                item["status"]="计算失败，详见 simulation.log"+(" · 沉积结果可查看" if item["dates"] else "")
        except (ValueError,OSError,KeyError,TypeError,AttributeError):
            item["status"]="结果尚不可读"
        yield item

class Handler(SimpleHTTPRequestHandler):
    server_version="Simulation/2"
    def reply(self,data,status=200):
        body=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type","application/json; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path=="/capabilities":
            return self.reply(dict(sediment=available()))
        if self.path=="/runs.json":
            return self.reply(list(records()))
        super().do_GET()

    def do_POST(self):
        host=f"127.0.0.1:{self.server.server_port}"
        if self.headers.get("Host")!=host or self.headers.get("Origin")!="http://"+host or self.headers.get_content_type()!="application/json":
            return self.send_error(403)
        try:
            length=int(self.headers.get("Content-Length",0))
            if not 0<length<=1000000: raise ValueError("请求大小异常")
            data=json.loads(self.rfile.read(length))
            if self.path=="/start":
                if not available():
                    return self.reply(dict(error="淤积模拟服务尚未接入"),503)
                uid=save(data)
                start(uid)
                return self.reply(dict(id=uid),202)
            self.send_error(404)
        except (ValueError,TypeError,KeyError,OSError,OverflowError) as exc:
            self.reply(dict(error=str(exc)),400)

if __name__=="__main__":
    os.chdir(dist)
    ThreadingHTTPServer(("127.0.0.1",int(sys.argv[1])),Handler).serve_forever()
