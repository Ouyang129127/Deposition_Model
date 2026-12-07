const ResultLogic = (() => {
  function read(raw, network) {
    if (!raw || raw.schema_version !== '1.0' || raw.thickness_unit !== 'm' || !Array.isArray(raw.times) || !raw.times.length || !Array.isArray(raw.segments)) throw Error('结果格式、版本或单位不正确');
    let previous = -Infinity;
    for (const time of raw.times) {
      if (typeof time !== 'string' || !/(Z|[+-]\d{2}:\d{2})$/.test(time)) throw Error('结果时间必须包含时区');
      const current = Date.parse(time);
      if (!Number.isFinite(current) || current <= previous) throw Error('结果时间必须有效且严格递增');
      previous = current;
    }
    const ids = new Set(network.segments.map(s => s.id)), byId = new Map();
    for (const row of raw.segments) {
      if (!row || !ids.has(row.segment_id) || byId.has(row.segment_id)) throw Error('结果包含未知或重复管段编号');
      if (!Array.isArray(row.thickness) || row.thickness.length !== raw.times.length || row.thickness.some(v => v !== null && (typeof v !== 'number' || !Number.isFinite(v) || v < 0))) throw Error('管段厚度序列无效或长度不匹配');
      byId.set(row.segment_id, row.thickness);
    }
    return {times:raw.times,segments:network.segments.map(s=>({...s,thickness:byId.get(s.id) || raw.times.map(()=>null)}))};
  }
  function ratio(segment, index) {const h=segment.thickness[index]; return h == null || !(segment.height>0) ? null : h/segment.height;}
  function summary(segments, index, threshold=0.4) {
    const valid=segments.map(s=>({id:s.id,value:ratio(s,index)})).filter(x=>x.value!==null);
    if (!valid.length) return {average:null,maximum:null,maximumId:'',high:null,validCount:0};
    const max=valid.reduce((a,b)=>b.value>a.value?b:a);
    return {average:valid.reduce((sum,x)=>sum+x.value,0)/valid.length,maximum:max.value,maximumId:max.id,high:valid.filter(x=>x.value>=threshold).length,validCount:valid.length};
  }
  return {read,ratio,summary};
})();
