// Pure frontend contracts, without a browser or access to a user's project.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const source = fs.readFileSync(path.join(__dirname,'../web/static/app.js'),'utf8');
function install(context,name) {
  const start = source.indexOf(`function ${name}(`);
  assert(start>=0,name);
  const end=source.indexOf('\n}',start)+2;
  vm.runInContext(source.slice(start,end),context);
}
const ctx=vm.createContext({
  curInfo:{voice_timeline:{words:[{at:2,w:'trước'},{at:3,w:'Toyota'},{at:4,w:'hybrid'},{at:5,w:'sau'}]}},
  VO:[{at:8,in:3,dur:4}], PLAN:[{src:'a',dur:2}],
  sceneStart:()=>8,
  TIMELINE_RUN:'',TIMELINE_SEQ:0,TIMELINE_QUEUE:[],TIMELINE_PLAYING:false,
  MIN_SEG:.2, maxDur:s=>s.videoLimit || Infinity,
  calls:0, playTimelineEvents(){ctx.calls++;ctx.TIMELINE_PLAYING=true;},
  cancelTimelinePresentation(){ctx.TIMELINE_QUEUE=[];ctx.TIMELINE_PLAYING=false;}
});
for (const name of ['sceneClaim','sceneStatus','receiveTimelineEvents','selectedSourceArrivals','capDur']) install(ctx,name);
assert.equal(ctx.sceneClaim({dur:2},0),'Toyota hybrid','voice trim/offset must map to the selected scene');
assert.equal(ctx.sceneStatus({src:'a',visual_quality:'NEEDS_REVIEW'},0).kind,'review');
assert.equal(ctx.sceneStatus({src:'a',visual_quality:'AUTO_PASS'},1).kind,'repeat');
assert.equal(ctx.sceneStatus({src:'',need:true},0).kind,'missing');
// Opening a completed project must not animate historical work.
ctx.receiveTimelineEvents({run:'old',events:[{seq:1},{seq:2}]},'/project',false);
assert.equal(ctx.calls,0);
// Polling the same event batch twice must not duplicate arrivals.
ctx.receiveTimelineEvents({run:'live',events:[{seq:1},{seq:2}]},'/project',true);
ctx.receiveTimelineEvents({run:'live',events:[{seq:1},{seq:2},{seq:3}]},'/project',true);
assert.equal(ctx.calls,1);
assert.equal(JSON.stringify(ctx.TIMELINE_QUEUE.map(x=>x.seq)),'[1,2,3]');
assert.equal(ctx.TIMELINE_SEQ,3);
assert.equal(ctx.capDur({},5.162,false),5.162,'loading must preserve voice timestamps');
assert.equal(ctx.capDur({videoLimit:4},5.162,false),4,'loading still enforces source length');
assert.equal(ctx.capDur({},5.162),5.16,'manual timing retains snapping');
// Opening a running project also treats ALL existing events as baseline.
ctx.TIMELINE_PLAYING=false;ctx.TIMELINE_QUEUE=[];ctx.calls=0;
ctx.receiveTimelineEvents({run:'running',events:[{seq:1},{seq:2}]},'/project',true,true);
assert.equal(ctx.calls,0);
assert.equal(ctx.TIMELINE_QUEUE.length,0);
ctx.receiveTimelineEvents({run:'running',events:[{seq:1},{seq:2},{seq:3}]},'/project',true);
assert.equal(ctx.calls,1);
assert.equal(JSON.stringify(ctx.TIMELINE_QUEUE.map(e=>e.seq)),'[3]');
assert.equal(ctx.selectedSourceArrivals({rows:[{src:'a'}]}).length,0,'snapshots cannot trigger flights');
assert.equal(JSON.stringify(ctx.selectedSourceArrivals({rows:[{src:'a'},{src:'b'}],selected:[1]}).map(a=>a.r.src)),'["b"]');
assert.equal(ctx.selectedSourceArrivals({rows:[{src:'',need:true}],selected:[0]}).length,0);
console.log('Frontend timeline contracts: 18 assertions passed');
