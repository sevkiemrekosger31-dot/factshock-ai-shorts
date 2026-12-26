"""Rendering contract tests using only synthetic media."""
import json
import subprocess
import unittest
from episodes import rotation,prepare
from firefall import yosemite
from visual_check import edit_map


class Motion(unittest.TestCase):
    def test_rotation_coverage(self):
        topics=[f['id'] for f in rotation()]
        subprocess.run(['node','-e',r"""
const {draw,cv,loadScene}=require('./motion.cjs');
const {diagram,cues}=require('./explain.cjs');
const {createCanvas}=require('@napi-rs/canvas');
const list=JSON.parse(process.argv[1]);
for(const id of list){
 if(!cues[id])throw Error('No cue for '+id);
 for(const u of [.15,.8])diagram(draw,id,4+u,u,5)
}
const pics={};
for(const k of [1,2,4,6,8]){
 const p=createCanvas(60,90),g=p.getContext('2d');
 g.fillStyle='#114488';g.fillRect(0,0,60,90);g.fillStyle='#ffac32';g.fillRect(29,0,4,90);pics[k]=p
}
for(const topic of ['yosemite-firefall','gecko-toes','popcorn-steam','recorded-voice']){
 const render=loadScene({topic,sources:[1,2,6,4,8,6,4,8,1]},pics);
 for(let n=1;n<=9;n++)render(n,n*3.4,.43);
 if(cv.data().length!==1080*1920*4)throw Error('Bad frame dimensions')
}
""",json.dumps(topics)],check=True)

    def test_light_story(self):
        fact=next(f for f in rotation() if f['id']=='yosemite-firefall')
        self.assertEqual(len(prepare(yosemite(),fact)['scenes']),9)
        shots=list(edit_map([1,2,4,6,8],9).values())
        self.assertEqual(shots[0],shots[-1])
        self.assertEqual(max(shots.count(k) for k in shots),2)

    def test_action_pivot_tracks_the_spoken_word(self):
        from episodes import feature,prompt
        import captions
        for fact in rotation():
            self.assertIn(fact['cue'],prompt(fact,75,'',''))
            if fact['id'] not in captions.CUE_WORDS:
                continue
            with self.subTest(topic=fact['id']):
                item=prepare(feature(fact['id']),fact)
                self.assertTrue(item['script'].endswith('.'))
                words=item['script'].split()
                raw=[dict(word=w,start=i*.42,end=(i+1)*.42) for i,w in enumerate(words)]
                timed,_=captions.align(item,raw,len(words)*.42)
                clock=item['action']
                moment=sum(item['scene_lengths'][:4])+clock['when']*item['scene_lengths'][4]
                self.assertIn(clock['word'],[captions.norm(w) for a,b,w in timed if abs(a-moment)<.01])
                captions.mark_action(item,[(a,b,'other') for a,b,_ in timed])
                self.assertNotIn('action',item)

    def test_pivot_interpolation_and_distinct_frames(self):
        subprocess.run(['node','-e',r"""
const {draw,cv,actionPhase}=require('./motion.cjs');
const {diagram}=require('./explain.cjs');
const assert=require('node:assert/strict');
for(const when of [.15,.5,.85]){
 const anchor={when,phase:.65};
 assert.equal(actionPhase(0,anchor),0);
 assert.equal(actionPhase(1,anchor),1);
 assert.ok(Math.abs(actionPhase(when,anchor)-.65)<.00001);
 for(let i=0;i<100;i++)assert.ok(actionPhase(i/100,anchor)<actionPhase((i+1)/100,anchor))
}
assert.equal(actionPhase(.45,null),.45);
for(const id of ['cuttlefish-colors','titan-rain','marble-line','soda-bubbles','goosebumps','sailing-rocks',
                 'cold-can','loose-laces','cool-spoon','bent-straw','spinning-egg','drinking-straw',
                 'microwave-plate','snack-flight','mirror-distance','touch-grid','quarter-edge','lcd-shades']){
 const still=u=>{draw.g.save();diagram(draw,id,5,u,5);draw.g.restore();return Buffer.from(cv.data())};
 const a=still(.01),b=still(.55);
 assert.ok(!a.equals(b),id);
 assert.ok(a.equals(still(.01)),id)
}
"""],check=True)
