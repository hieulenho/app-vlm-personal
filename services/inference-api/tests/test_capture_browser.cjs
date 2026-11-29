// Offline browser-loop regression; no browser, network, or live application.
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const html = fs.readFileSync(path.resolve(__dirname, '../../../apps/web/ObjectDetection/wwwroot/index.html'), 'utf8');
const scripts = [...html.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script>/g)].map(m => m[1]);
for (const script of scripts) new vm.Script(script);
let tick, resolveBitmap, closed=0;
const events=[];
const ctx={clearRect(){},fillRect(){events.push('paint')},drawImage(){events.push('image')},save(){},restore(){},translate(){}};
const canvas={width:640,height:480,parentElement:{clientWidth:640,clientHeight:480,appendChild(){}},getContext:()=>ctx};
let result={frame_jpeg:'AA==',detections:[],worker:{},stale:false};
const status={hidden:true,textContent:''};
const document={getElementById:id=>id==='directCaptureStatus'?status:id==='canvas'||id==='detectionOverlay'?canvas:null,createElement:()=>({style:{},setAttribute(){}})};
const window={};
const sandbox={window,document,console,FormData:class{append(){}},setInterval:fn=>(tick=fn,1),clearInterval(){},Date,
 fetch:async url=> url.includes('/start')?{ok:true}:url.startsWith('data:')?{blob:async()=>({})}:{ok:true,json:async()=>{events.push('json');return result}},
 createImageBitmap:async()=>({width:640,height:480,close(){closed++}})};
vm.createContext(sandbox);
for(const script of scripts) vm.runInContext(script,sandbox);
window.renderBoxesOnCanvas=()=>events.push('boxes');
(async()=>{
 await window.startDirectCaptureStream(null,'video','canvas','http://test/','0','vlm',true);
 await tick();
 assert.deepEqual(events,['json','paint','image','boxes']);
 assert.equal(closed,1);
 result={...result,error:'inference failed',stale:true}; await tick();
 assert.equal(status.textContent,'inference failed');
 sandbox.createImageBitmap=()=>new Promise(resolve=>{resolveBitmap=resolve});
 const pending=tick();
 while(!resolveBitmap) await Promise.resolve();
 window.stopDetectionStream(); const before=events.length;
 resolveBitmap({width:640,height:480,close(){closed++}}); await pending;
 assert.equal(events.length,before,'stopped session must not paint');
 assert.equal(closed,3,'cancelled bitmap must be released');
 console.log('PASS: inline JavaScript parses; atomic paint; visible errors; stopped-session suppression; bitmap cleanup');
})().catch(e=>{console.error(e);process.exitCode=1});
