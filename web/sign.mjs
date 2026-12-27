// Order matters. Use the original unmirrored Holistic result before V5 smoothing.
const body = [0,2,5,11,12,13,14];
const fingers = [0,4,5,8,9,12,13,16,17,20];
function select(points, indices) {
  const chosen = indices.map(i => points?.[i]);
  if (!chosen.every(p => p && [p.x,p.y].every(v => Number.isFinite(v) && Math.abs(v)<=2)
      && (p.visibility ?? 1)>=.45)) return null;
  return chosen.flatMap(p => [p.x,p.y]);
}
export function frame(result) {
  const pose = select(result?.poseLandmarks?.[0], body);
  if (!pose) return null;
  const width = Math.hypot(pose[6]-pose[8],pose[7]-pose[9]);
  if (width<.045 || width>1) return null;
  const hands = [result.leftHandLandmarks,result.rightHandLandmarks].map(group =>
    select(group?.[0]?.map(p=>p && ({x:p.x,y:p.y})), fingers));
  if (!hands.some(Boolean)) return null;
  const xy = [...pose,...hands.flatMap(h => h || Array(20).fill(0))];
  const relative = hands.map(h => h?.map((v,i) =>
    (v-(pose[6+i%2]+pose[8+i%2])/2)/width));
  return {xy,relative};
}
function moving(a,b) {
  return a.relative.some((hand,i) => {
    const prev=b.relative[i];
    if (!hand || !prev) return false;
    let distance=0;
    for(let k=0;k<20;k+=2) distance+=Math.hypot(hand[k]-prev[k],hand[k+1]-prev[k+1]);
    return distance/10>.04;
  });
}
export class Segment {
  constructor(){ this.reset(); }
  reset(){ this.frames=[]; this.streak=0; this.active=false; this.lastMotion=0; }
  push(result,ms){
    if(!Number.isFinite(ms)){this.reset();return}
    const next=frame(result);
    const previous=this.frames.at(-1);
    if(previous && (ms<=previous.ms || ms-previous.ms>230)) this.reset();
    // Require consecutive observations to start. Missing frames cannot
    // count towards the visible pause that ends a sign.
    if(!next){
      this.streak=0;
      if(this.active) this.lastMotion=ms;
      return;
    }
    if(this.frames.length && moving(next,previous)){
      this.streak++;
      this.lastMotion=ms;
      if(this.streak>=3) this.active=true;
    } else this.streak=0;
    this.frames.push({...next,ms});
    if(!this.active){
      while(this.frames.length>160 || this.frames[0].ms<ms-300) this.frames.shift();
    } else if(this.frames.length>160 || ms-this.frames[0].ms>5500){
      this.reset();
      return 'long';
    } else if(ms-this.lastMotion>=420){
      const clip=this.frames;
      this.reset();
      if(clip.length>=10 && clip.at(-1).ms-clip[0].ms>=600)
        return new Float32Array(clip.flatMap(f=>f.xy));
    }
  }
}

export function listen(canvas,active,status,review){
  const segment=new Segment();
  let pending=false, disabled=false, request;
  canvas.addEventListener('shutdown',()=>{disabled=true;request?.abort();segment.reset()},{once:true});
  const available=()=>!disabled && active() && document.getElementById('draftBox').hidden &&
    !document.getElementById('captureSample').hidden;
  return async (result,ms)=>{
    if(pending || !available()){segment.reset();return}
    const clip=segment.push(result,ms);
    if(!clip) return;
    if(clip==='long') return status('Try one shorter sign and pause.');
    pending=true;
    status('Checking sign locally…');
    request=new AbortController();
    const timer=setTimeout(()=>request.abort(),5000);
    try {
      const response=await fetch('/sign',{method:'POST',body:clip,mode:'same-origin',redirect:'error',
        headers:{'Content-Type':'application/octet-stream'},signal:request.signal});
      if(!response.ok) {
        if(response.status===503){
          if(available()) status('Sign model unavailable. Tracking only.');
          disabled=true;
          return;
        }
        throw Error();
      }
      const {label}=await response.json();
      if(!available()) return;
      if(typeof label==='string' && label.trim() && label.length<=100) review(label);
      else status('Sign unclear. Try again and pause with your hands visible.');
    } catch {
      if(available()) status('Could not check sign. Try again.');
    } finally {clearTimeout(timer);pending=false}
  };
}
