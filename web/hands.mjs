import {setup} from "./sample.mjs";
import {HandLandmarker, FaceLandmarker} from '/assets/vision_bundle.mjs';

const faceEdges = ['LEFT_EYEBROW','RIGHT_EYEBROW','LEFT_EYE','RIGHT_EYE','LIPS']
  .flatMap(name => FaceLandmarker['FACE_LANDMARKS_' + name]);
const bodyEdges = [[11,12],[11,13],[13,15],[12,14],[14,16],[11,23],[12,24]]
  .map(([start,end]) => ({start,end}));
// Only pose supplies meaningful per-point visibility.
const visible = p => p &&
  p.x >= 0 && p.x <= 1 && p.y >= 0 && p.y <= 1;

function overlay(ctx, points, edges, color, width, radius=0) {
  const {width:w,height:h} = ctx.canvas;
  ctx.strokeStyle=color;
  ctx.lineWidth=width;
  ctx.beginPath();
  for (const {start,end} of edges) {
    const a=points[start], b=points[end];
    if (!visible(a) || !visible(b)) continue;
    ctx.moveTo(a.x*w,a.y*h);
    ctx.lineTo(b.x*w,b.y*h);
  }
  ctx.stroke();
  if (!radius) return;
  ctx.fillStyle='#233cbf';
  for (const p of points.filter(visible)) {
    ctx.beginPath();
    ctx.arc(p.x*w,p.y*h,radius,0,2*Math.PI);
    ctx.fill();
    ctx.stroke();
  }
}

function render(ctx,result) {
  const hands=[...result.leftHandLandmarks,...result.rightHandLandmarks].filter(p=>p.length===21 && p.some(visible));
  const face=result.faceLandmarks[0], pose=result.poseLandmarks[0];
  const labels=[hands.length===1?'1 hand':hands.length+' hands'];
  if (pose) {
    const body=pose.map(p => (p.visibility ?? 1) >= .55 ? p : null);
    overlay(ctx,body,bodyEdges,'#84daff',3);
    if (visible(body[11]) && visible(body[12])) labels.push('shoulders');
  }
  if (face?.some(visible)) {
    overlay(ctx,face,faceEdges,'#9fffe9',1.5);
    labels.push('face');
  }
  for (const hand of hands) overlay(ctx,hand,HandLandmarker.HAND_CONNECTIONS,'#23efcc',3,5);
  return labels.join(' · ');
}

export function start(video,canvas,label,active,failed,onFrame) {
  const ctx=canvas.getContext('2d');
  const perf=document.getElementById('perf');
  const sample=setup(video,active);
  let worker,timeout,raf,stamp,last=-1,closed=false;
  let count=0,sum=0,begin=0;
  function stop() {
    closed=true;
    clearTimeout(timeout);
    cancelAnimationFrame(raf);
    worker?.terminate();
    canvas.removeEventListener('shutdown',stop);
  }
  canvas.addEventListener('shutdown',stop);
  function launch(delegate) {
    const current=new Worker('/tracker.js');
    worker=current;
    perf.textContent='Loading '+delegate;
    function retry() {
      if (closed || worker!==current) return;
      clearTimeout(timeout);
      cancelAnimationFrame(raf);
      current.terminate();
      if (delegate==='GPU' && active()) {
        count=sum=0;
        launch('CPU');
      } else {stop();failed()}
    }
    current.onerror=retry;
    timeout=setTimeout(retry,20000);
    // One frame in flight. A slow detector cannot build a backlog.
    async function send() {
      if (closed || worker!==current || !active()) return;
      if (video.readyState<2 || last===video.currentTime) {
        raf=requestAnimationFrame(send);
        return;
      }
      last=video.currentTime;
      stamp=performance.now();
      const width=Math.min(960,video.videoWidth);
      const height=Math.round(width*video.videoHeight/video.videoWidth);
      try {
        const image=await createImageBitmap(video,{resizeWidth:width,resizeHeight:height});
        if (closed || worker!==current || !active()) {image.close();return}
        timeout=setTimeout(retry,10000);
        current.postMessage({image,stamp},[image]);
      } catch {retry()}
    }
    current.onmessage=({data})=>{
      if (closed || worker!==current || !active()) {data.image?.close();return}
      clearTimeout(timeout);
      if (data.error) return retry();
      if (data.ready) {begin=performance.now();send();return}
      const {image,result,ms}=data;
      try {
        if (canvas.width!==image.width || canvas.height!==image.height) {
          canvas.width=image.width;canvas.height=image.height;
        }
        ctx.drawImage(image,0,0);
        label.textContent=render(ctx,result);
        canvas.hidden=false;
        sample(result,stamp);
        onFrame?.(result,stamp);
        count++;sum+=ms;
        const now=performance.now();
        if (now-begin>=1000) {
          perf.textContent=delegate+' · '+(1000*count/(now-begin)).toFixed(1)+' FPS · '+Math.round(sum/count)+' ms';
          count=sum=0;begin=now;
        }
        send();
      } catch {retry()} finally {image.close()}
    };
    current.postMessage({delegate});
  }
  launch(location.hash==='#gpu'?'GPU':'CPU');
}
