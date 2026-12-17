import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {PresenceGroup,createPresenceComponent} from '@fluentui/react-components';
const root=createRoot(document.getElementById('root'));
const fade=(a,b)=>({keyframes:[{opacity:a},{opacity:b}],duration:200,easing:'cubic-bezier(0.33,0,0.67,1)'});
const Fade=createPresenceComponent({enter:fade(0,1),exit:fade(1,0)});
let offsets;
window.show=keys=>{flushSync(()=>root.render(<PresenceGroup>
 {keys.map(k=><Fade key={k}><div data-key={k}>{k}</div></Fade>)}
</PresenceGroup>));
 offsets=new Map(document.getAnimations().filter(a=>a.playState!=='finished').map(a=>[a,a.playState==='paused'?a.currentTime:0]));
};
window.sample=async time=>{
 const animations=[...offsets.keys()].filter(a=>a.playState!=="idle"&&a.playState!=="finished");
 for(const a of animations){a.pause();a.currentTime=time+offsets.get(a)}
 if(animations.some(a=>a.currentTime>=200)){
  for(const a of animations)if(a.currentTime>=200)a.finish();
  await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
 }
 return Array.from(document.querySelectorAll('[data-key]'),el=>[el.dataset.key,+getComputedStyle(el).opacity]);
};
