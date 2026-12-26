// Fixed order, unmirrored camera coordinates. Missing data stays explicit.
const range=(n,start=0)=>Array.from({length:n},(_,i)=>start+i);
const indices={arms:range(6,11),left:range(21),right:range(21),
  face:[70,105,107,336,334,300,33,133,159,145,362,263,386,374,1,61,291,13,14]};
const valid=p=>p && p.x>=0 && p.x<=1 && p.y>=0 && p.y<=1 &&
  Number.isFinite(p.x) && Number.isFinite(p.y);
const joint=p=>valid(p) && (p.visibility??1)>=.55;
export function extract(result,aspect=1) {
  const pose=result.poseLandmarks[0];
  const a=pose?.[11], b=pose?.[12];
  if (!joint(a)||!joint(b)) return null;
  const span=Math.hypot((a.x-b.x)*aspect,a.y-b.y);
  if (!Number.isFinite(span)||span<.05) return null;
  const x=(a.x+b.x)/2, y=(a.y+b.y)/2;
  function group(points,key) {
    return indices[key].map(i=>{
      const p=points?.[i];
      if (!(key==='arms'?joint:valid)(p)) return null;
      return [Math.round((p.x-x)*aspect/span*10000)/10000,
              Math.round((p.y-y)/span*10000)/10000];
    });
  }
  return {arms:group(pose,'arms'),left:group(result.leftHandLandmarks[0],'left'),
    right:group(result.rightHandLandmarks[0],'right'),face:group(result.faceLandmarks[0],'face')};
}

const complete=group=>group?.every(Boolean);
export const ready=p=>!!(p && complete(p.left) && complete(p.right) &&
  complete(p.face) && p.arms.slice(0,4).every(Boolean));

export function score(frames) {
  const n=frames.length;
  const count=test=>frames.filter(f=>f.points && test(f.points)).length;
  const percent=test=>100*count(test)/(n||1);
  const hands=percent(p=>complete(p.left)&&complete(p.right));
  const elbows=percent(p=>p.arms[2]&&p.arms[3]);
  const face=percent(p=>complete(p.face));
  const fps=n/4;
  const value=Math.round(.5*hands+.2*elbows+.15*face+15*Math.min(1,fps/20));
  const reasons=[];
  if (!ready(frames[0]?.points)||!ready(frames.at(-1)?.points)) reasons.push('Keep your hands, elbows and face visible at both ends');
  if (hands<90) reasons.push('Keep both hands in frame');
  if (elbows<75) reasons.push('Step back to show both elbows');
  if (face<85) reasons.push('Keep your face in view');
  if (fps<12) reasons.push('Low frame rate');
  let last=0;
  for (const f of frames) {
    if (complete(f.points?.left)&&complete(f.points?.right)) {
      if (f.ms-last>250) break;
      last=f.ms;
    }
  }
  if (4000-last>250) reasons.push('Tracking gap over 250 ms');
  if (value<80 && !reasons.length) reasons.push('Low coverage');
  return {accepted:!reasons.length,value,fps,hands,elbows,face,reasons};
}

// Postprocess only. Preserve measured coordinates and avoid extrapolation.
export function prepare(frames) {
  const out=structuredClone(frames);
  for (const [key,ids] of Object.entries(indices)) {
    for (let j=0;j<ids.length;j++) {
      let last=-1;
      for (let i=0;i<frames.length;i++) {
        const p=frames[i].points?.[key][j];
        if (!p) continue;
        if (last>=0 && i>last+1 && i-last<=3) {
          const span=frames[i].ms-frames[last].ms;
          const a=frames[last].points[key][j];
          if (span<=180 && Math.hypot(p[0]-a[0],p[1]-a[1])<.25) {
            for (let k=last+1;k<i;k++) {
              if (!out[k].points) continue;
              const t=(frames[k].ms-frames[last].ms)/span;
              out[k].points[key][j]=a.map((x,d)=>x+(p[d]-x)*t);
            }
          }
        }
        last=i;
      }
      const track=out.map(f=>f.points?.[key][j]);
      for (let i=1;i<track.length-1;i++) {
        const a=track[i-1], b=track[i], c=track[i+1];
        if (!a||!b||!c) continue;
        const span=frames[i+1].ms-frames[i-1].ms;
        if (span>180 || Math.max(Math.hypot(a[0]-b[0],a[1]-b[1]),Math.hypot(c[0]-b[0],c[1]-b[1]))>.08) continue;
        const t=(frames[i].ms-frames[i-1].ms)/span;
        out[i].points[key][j]=b.map((x,d)=>+(x*.6+.4*(a[d]+t*(c[d]-a[d]))).toFixed(5));
      }
    }
  }
  return out;
}

export function setup(video,active) {
  const get=id=>document.getElementById(id);
  const box=get('samples'), capture=get('captureSample'), save=get('saveSample'), clear=get('clearSample');
  const tell=text=>{get('status').textContent=text};
  let frames=[], start=null, timeout, stable=null, last=null, report;
  function reset() {
    get("cue").textContent="";
    clearTimeout(timeout);
    frames=[]; start=stable=last=report=null;
    capture.hidden=false;
    save.hidden=clear.hidden=true;
  }
  reset();
  box.hidden=false;
  box.onreset=()=>{reset();box.hidden=true;capture.onclick=save.onclick=clear.onclick=box.onreset=null};
  clear.onclick=()=>{reset();tell('Sample discarded.')};
  capture.onclick=()=>{
    if (!active() || capture.hidden) return;
    capture.hidden=true; clear.hidden=false;
    get("cue").textContent="Waiting for both hands, elbows and face";
    tell('Waiting for both hands, elbows and face. Hold still until capture starts.');
    timeout=setTimeout(()=>{reset();tell('Could not start. Step back, show both hands and elbows, then retry.')},15000);
  };
  function finish() {
    if (!active()) return;
    report=score(frames);
    const summary=report.value+'/100 · '+report.fps+' FPS. ';
    if (!report.accepted) {
      tell(summary+report.reasons.join('. ')+'. Retry capture.');
      reset();
      return;
    }
    save.hidden=false;
    get("cue").textContent=summary;
    tell(summary+'Passed capture checks. Save locally or discard.');
  }
  save.onclick=()=>{
    if (!active() || save.hidden) return;
    const data=JSON.stringify({schema:'isl-xy-2',indices,report,frames,processed:prepare(frames)});
    const url=URL.createObjectURL(new Blob([data],{type:'application/json'}));
    const link=document.createElement('a');
    link.href=url; link.download='ISL-sample-v2.json'; link.click();
    setTimeout(()=>URL.revokeObjectURL(url),1000);
  };
  return (result,now)=>{
    if (!capture.hidden || report) return;
    const points=extract(result,video.videoWidth/video.videoHeight);
    if (start===null) {
      if (!ready(points)) {stable=null;return}
      if (stable===null || now-last>180) stable=now;
      last=now;
      if (now-stable<350) return;
      start=now;
      get("cue").textContent="Move now · 4 seconds";
      tell('Capturing for 4 seconds. Move now.');
      clearTimeout(timeout);
      timeout=setTimeout(finish,Math.max(0,4000-(performance.now()-start)));
    }
    const ms=Math.round(now-start);
    if (ms>=4000 || frames.length>=120 || ms-(frames.at(-1)?.ms??-30)<30) return;
    frames.push({ms,points});
  };
}
