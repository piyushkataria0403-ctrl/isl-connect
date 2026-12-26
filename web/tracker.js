// Classic worker keeps the local WASM loader compatible with importScripts.
let tracker;
self.onmessage=async ({data:{delegate,image,stamp}})=>{
  try {
    if (delegate) {
      const {FilesetResolver,HolisticLandmarker}=await import('/assets/vision_bundle.mjs');
      const files=await FilesetResolver.forVisionTasks('/assets');
      tracker=await HolisticLandmarker.createFromOptions(files,{
        ...(delegate==='GPU'?{canvas:new OffscreenCanvas(1,1)}:{}),baseOptions:{modelAssetPath:'/holistic.task',delegate},runningMode:'VIDEO'
      });
      postMessage({ready:true});
      return;
    }
    const begin=performance.now();
    const {leftHandLandmarks,rightHandLandmarks,poseLandmarks,faceLandmarks}=tracker.detectForVideo(image,stamp);
    const ms=performance.now()-begin;
    postMessage({image,ms,result:{leftHandLandmarks,rightHandLandmarks,poseLandmarks,faceLandmarks}},[image]);
  } catch (e) { console.warn(e.message); image?.close(); postMessage({error:true}); }
};
