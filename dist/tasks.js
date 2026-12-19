function setupTasks(){
  const title=$('titleInput'), body=$('inputRows'), error=$('error');
  const fields=['year','month','total_water_m3','common_inlet_ss_mg_L'];
  $('exportInput').onclick=()=>{
    try{
      const data=check(rows());
      const book=XLSX.utils.book_new();
      XLSX.utils.book_append_sheet(book,XLSX.utils.aoa_to_sheet([fields,...data]),'逐月输入');
      XLSX.writeFile(book,(title.value.trim().replace(/[^a-zA-Z0-9一-鿿_-]/g,'_')||'逐月输入')+'.xlsx');
      error.textContent='';
    }catch(err){error.textContent=err.message}
  };
  function add(month='',water='',ss=''){
    const tr=body.insertRow();
    [month,water,ss].forEach((v,i)=>{
      const input=document.createElement('input');
      input.type=i?'number':'month';
      if(i){input.step='any';input.min='0'}
      input.value=v;
      input.setAttribute('aria-label',['月份','月总水量','入口 SS'][i]);
      tr.insertCell().append(input);
    });
    const del=document.createElement('button');
    del.textContent='删除';del.style.fontSize='14px';
    del.onclick=()=>{tr.remove();error.textContent=''};
    tr.insertCell().append(del);
    return tr;
  }
  function rows(){
    return Array.from(body.rows,tr=>{
      const [m,w,c]=tr.querySelectorAll('input');
      return [...(m.value?m.value.split('-'):['','']),w.value,c.value];
    });
  }
  $('inputBtn').onclick=()=>{
    body.replaceChildren();add();title.value='';error.textContent='';
    $('taskInfo').textContent='正在检查淤积模拟服务…';
    $('submit').disabled=true;
    fetch('/capabilities',{cache:'no-store'}).then(res=>res.json()).then(info=>{
      $('submit').disabled=!info.sediment;
      $('taskInfo').textContent=info.sediment?'':'淤积模拟服务尚未接入，可先导出输入。';
    }).catch(()=>{$('taskInfo').textContent='服务未连接，可先导出输入。'});

    $('modal').classList.add('open');title.focus();
  };
  $('cancel').onclick=()=>$('modal').classList.remove('open');
  $('addRow').onclick=()=>{
    const prev=body.lastElementChild?.querySelector('input');
    const next=prev?.value ? prev.cloneNode() : null;
    if(next)next.stepUp();
    add(next?.value).querySelector('input').focus();
    error.textContent='';
  };
  $('template').onclick=()=>{
    const book=XLSX.utils.book_new();
    XLSX.utils.book_append_sheet(book,XLSX.utils.aoa_to_sheet([fields,...rows().map(r=>r.slice(0,2).map(v=>v?Number(v):''))]),'逐月输入');
    XLSX.writeFile(book,'逐月模拟输入.xlsx');
  };
  function check(data){
    if(!data.length)throw Error('请至少添加一个月');
    let previous;
    return data.map((row,i)=>{
      const r=row.map(v=>String(v).trim()===''?NaN:Number(v));
      const [y,m,w,c]=r;
      if(r.length!==4||!r.every(Number.isFinite)||!Number.isInteger(y)||y<1000||y>9999||!Number.isInteger(m)||m<1||m>12||w<=0||c<0)
        throw Error('第 '+(i+1)+' 行请填写有效月份、正水量和非负 SS。');
      if(i && y*12+m!==previous+1)throw Error('第 '+(i+1)+' 行月份须紧接上月，请检查缺月或重复。');
      previous=y*12+m;
      return r;
    });
  }
  $('uploadBtn').onclick=()=>$('fileInput').click();
  $('fileInput').onchange=async e=>{
    try{
      const file=e.target.files[0];if(!file)return;
      const book=XLSX.read(await file.arrayBuffer(),{type:'array'});
      const [header,...data]=XLSX.utils.sheet_to_json(book.Sheets[book.SheetNames[0]],{header:1,defval:'',blankrows:false});
      if(header?.join()!==fields.join())throw Error('请使用下载模板中的四列及原顺序');
      const valid=check(data);
      body.replaceChildren();
      valid.forEach(([y,m,w,c])=>add(y+'-'+String(m).padStart(2,'0'),w,c));
      error.textContent='';
    }catch(err){error.textContent=err.message}finally{e.target.value=''}
  };
  async function post(path,data){
    const response=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
    if(!response.headers.get('content-type')?.includes('application/json'))throw Error('请通过双击启动打开新版服务');
    const result=await response.json();
    if(!response.ok)throw Error(result.error);
    return result;
  }
  $('submit').onclick=async()=>{
    if($('submit').disabled)return;
    error.textContent='';
    try{
      const name=title.value.trim();
      if(!name)throw Error('请填写项目说明');
      const data=check(rows());

      $('modal').inert=true;
      const {id}=await post('/start',{name,rows:data});
      $('submit').disabled=true;
      $('taskInfo').textContent='已提交 · '+id+'。关闭后刷新结果查看进度。';
    }catch(err){error.textContent=err.message}finally{$('modal').inert=false}
  };
}
