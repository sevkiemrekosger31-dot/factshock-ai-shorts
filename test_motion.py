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
