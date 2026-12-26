"""Evaluate reviewed, pre-cut clips via V5's local tracker. No recorded frames saved."""
import argparse
from collections import Counter
import csv
import json
import os
from pathlib import Path
from threading import Thread

import numpy as np
from local_speech import LocalServer, ROOT, verify_vision
from sign_model import SignModel
from slgcn import GraphModel

# One tracker per clip. Never carry tracking state from one signer to the next.
EXTRACT = """async input => {
  const {frame}=await import('/sign.mjs');
  const {FilesetResolver,HolisticLandmarker}=await import('/assets/vision_bundle.mjs');
  const video=document.createElement('video');
  const url=URL.createObjectURL(input.files[0]);
  let tracker;
  function wait(event){
    return new Promise((resolve,reject)=>{
      const timer=setTimeout(()=>reject(Error('timeout')),4000);
      video['on'+event]=()=>{clearTimeout(timer);resolve()};
      video.onerror=()=>{clearTimeout(timer);reject(Error('decode'))};
    });
  }
  try {
    const ready=wait('loadeddata');
    video.muted=true;video.preload='auto';video.src=url;
    await ready;
    if(!(video.duration>=.4 && video.duration<=6.4) ||
        video.videoWidth*video.videoHeight>9000000)return [];
    tracker=await HolisticLandmarker.createFromOptions(await FilesetResolver.forVisionTasks('/assets'),
      {baseOptions:{modelAssetPath:'/holistic.task',delegate:'CPU'},runningMode:'VIDEO'});
    const rows=[];
    for(let ms=0;ms<video.duration*1000-20;ms+=40){
      if(ms){const seek=wait('seeked');video.currentTime=ms/1000;await seek}
      const row=frame(tracker.detectForVideo(video,ms));
      if(row) rows.push(row.xy);
    }
    return rows;
  } finally {tracker?.close();URL.revokeObjectURL(url)}
}"""


def evaluate(entries, labels, classify):
    counts = Counter(known=0, correct=0, rejected_known=0, unknown=0, false_accept=0)
    for name, expected in entries:
        if expected != '?' and expected not in labels:
            raise ValueError('Unrecognized reference label')
        label = classify(name)
        if expected == '?':
            counts['unknown'] += 1
            counts['false_accept'] += int(label is not None)
        else:
            counts['known'] += 1
            counts['correct'] += int(label == expected)
            counts['rejected_known'] += int(label is None)
    if not counts.total():
        raise ValueError('No samples')
    return dict(counts)


def main():
    from playwright.sync_api import sync_playwright
    parser = argparse.ArgumentParser()
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--model',choices=['lstm','slgcn-pilot'],default='slgcn-pilot')
    args = parser.parse_args()
    verify_vision()
    model = (SignModel if args.model=='lstm' else GraphModel)(ROOT/'models')
    root = args.manifest.resolve().parent
    if args.manifest.stat().st_size > 1_000_000:
        parser.error('Manifest too large')
    with args.manifest.open(encoding='utf-8-sig', newline='') as stream:
        entries = [(r['file'], r['label']) for r in csv.DictReader(stream)]
    if len(entries)>5000:
        parser.error('Too many clips')
    with LocalServer(None) as server, sync_playwright() as pw:
        server.vision = True
        Thread(target=server.serve_forever,daemon=True).start()
        browser = pw.chromium.launch(executable_path=os.getenv('CHROME_BIN'))
        page = browser.new_page(service_workers='block')
        origin = 'http://' + server.host
        page.route('**/*', lambda r: r.continue_() if r.request.url.startswith(origin+'/') else r.abort())
        page.goto(origin)
        page.evaluate("()=>{const el=document.createElement('input');el.type='file';document.body.append(el)}")
        picker = page.locator('input[type=file]')

        def classify(name):
            path = (root/name).resolve(strict=True)
            if (not path.is_relative_to(root) or path.suffix.lower() not in {'.mp4','.mov','.webm'}
                    or not path.is_file() or path.stat().st_size>32_000_000):
                raise ValueError('Invalid clip')
            picker.set_input_files(path)
            rows = picker.evaluate(EXTRACT)
            if len(rows)<10:
                return None
            return model.recognize(np.asarray(rows,dtype='<f4').tobytes())

        try:
            print(json.dumps(evaluate(entries,model.labels,classify)))
        finally:
            browser.close()
            server.shutdown()


if __name__ == '__main__':
    main()
